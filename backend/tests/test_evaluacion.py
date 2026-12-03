"""Conjunto de evaluación y comando (tareas 2.1, 2.2 y 2.3 de atenea-producto-confiable)."""
from __future__ import annotations

import copy
import importlib.util
import json
import os

import pytest

from app.config import cargar
from app.evaluacion import (ESTADOS_CITABLES, MIN_NO_RESPONDIBLES, MIN_RESPONDIBLES, SECCIONES, ErrorEvaluacion,
                            _clave, cargar_conjunto, datos_no_soportados, hash_nucleo, validar)
from app.rag import Indice
from conftest import RAIZ

CONJUNTO = RAIZ / "data" / "evaluacion.json"
VARS = ("ATENEA_SKIP_DOTENV", "ATENEA_DB_PATH", "ATENEA_ROUTER_MODE", "ATENEA_REMOTE_ENABLED", "ATENEA_LLM_ENABLED")


@pytest.fixture(scope="module")
def indice():
    return Indice(cargar())


@pytest.fixture()
def conjunto():
    return cargar_conjunto(CONJUNTO)


def _con_hash(c: dict) -> dict:
    c["hash_nucleo"] = hash_nucleo(c["nucleo_fijo"])
    return c


# ---------------------------------------------------------------- 2.1
def test_evaluacion_tres_secciones_disjuntas(conjunto):
    claves = {}
    for s in SECCIONES:
        assert isinstance(conjunto[s], list) and conjunto[s], s
        for p in conjunto[s]:
            k = _clave(p["q"])
            assert k not in claves, f"{p['id']} repetida con {claves.get(k)}"
            claves[k] = p["id"]


def test_evaluacion_fragmentos_esperados_existen_y_son_vigentes(conjunto, indice):
    frag = {f.fragmento_id: f for f in indice.fragmentos}
    for s in SECCIONES:
        for p in conjunto[s]:
            if p.get("respondible") is True:
                f = frag[p["fragmento_esperado"]]
                assert f.doc_id == p["doc_esperado"], p["id"]
                assert f.estado in ESTADOS_CITABLES, p["id"]
                assert p["nota"].strip(), p["id"]


def test_evaluacion_calibracion_es_p01_p12_del_corpus(conjunto, indice):
    ids = [p["id"] for p in conjunto["calibracion"]]
    assert ids == [f"P{i:02d}" for i in range(1, 13)]
    assert [p["q"] for p in conjunto["calibracion"]] == [p["q"] for p in indice.preguntas_calibracion]


# ---------------------------------------------------------------- 2.2
def test_evaluacion_nucleo_cumple_minimos_y_hash(conjunto, indice):
    doc = [p for p in conjunto["nucleo_fijo"] if p["tipo"] == "documental"]
    assert sum(p["respondible"] is True for p in doc) >= MIN_RESPONDIBLES == 20
    assert sum(p["respondible"] is False for p in doc) >= MIN_NO_RESPONDIBLES == 10
    assert any(p["tipo"] == "general" for p in conjunto["nucleo_fijo"])
    assert conjunto["version_nucleo"] == 1
    assert conjunto["hash_nucleo"] == hash_nucleo(conjunto["nucleo_fijo"])
    validar(conjunto, indice)


# ---------------------------------------------------------------- 2.3: fallos del contrato
def test_evaluacion_falla_respondible_sin_etiqueta(conjunto, indice):
    c = copy.deepcopy(conjunto)
    c["nucleo_fijo"][0]["fragmento_esperado"] = None
    with pytest.raises(ErrorEvaluacion, match="N01: respondible sin"):
        validar(_con_hash(c), indice)


def test_evaluacion_falla_por_debajo_del_minimo(conjunto, indice):
    c = copy.deepcopy(conjunto)
    no_resp = [p for p in c["nucleo_fijo"] if p["tipo"] == "documental" and p["respondible"] is False]
    for p in no_resp[: len(no_resp) - (MIN_NO_RESPONDIBLES - 1)]:  # deja 9 no respondibles
        c["nucleo_fijo"].remove(p)
    with pytest.raises(ErrorEvaluacion, match="mínimo 10"):
        validar(_con_hash(c), indice)


def test_evaluacion_falla_si_el_nucleo_cambia_sin_version(conjunto, indice):
    c = copy.deepcopy(conjunto)
    c["nucleo_fijo"][0]["q"] = "¿Qué día empieza el período académico 2026-1?"
    with pytest.raises(ErrorEvaluacion, match="requiere una versión nueva"):
        validar(c, indice)


def test_evaluacion_falla_por_pregunta_duplicada(conjunto, indice):
    c = copy.deepcopy(conjunto)
    c["nucleo_fijo"][0]["q"] = conjunto["calibracion"][0]["q"]
    with pytest.raises(ErrorEvaluacion, match="duplicada"):
        validar(_con_hash(c), indice)


def test_evaluacion_banco_admite_preguntas_sin_etiqueta(conjunto, indice):
    c = copy.deepcopy(conjunto)
    c["banco_abierto"].append({"id": "B99", "q": "¿Hay cursos de verano?", "tipo": "documental",
                               "respondible": None, "doc_esperado": None, "fragmento_esperado": None, "nota": ""})
    validar(c, indice)


def test_evaluacion_datos_no_soportados():
    fuente = "La inscripción se realiza entre el 12 y el 23 de enero de 2026."
    assert datos_no_soportados("Del 12 al 23 de enero de 2026.", fuente) == set()
    assert datos_no_soportados("Hasta el 30 de marzo de 2027, según D99.", fuente) == {
        "cifra:30", "mes:marzo", "anio:2027", "cifra:2027", "doc:D99"}
    assert datos_no_soportados("15 días hábiles", "quince días hábiles") == set()


# ---------------------------------------------------------------- 2.3: comando
def _cargar_comando():
    spec = importlib.util.spec_from_file_location("evaluar_rag", RAIZ / "scripts" / "evaluar_rag.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_evaluacion_comando_reproducible(tmp_path, monkeypatch):
    for v in VARS:  # el comando fija su entorno; monkeypatch lo restaura al terminar
        monkeypatch.setenv(v, os.environ.get(v, ""))
    cmd = _cargar_comando()
    salidas = []
    for n in (1, 2):
        d = tmp_path / f"r{n}"
        assert cmd.main(["--salida", str(d), "--fecha", "2000-01-01"]) == 0
        salidas.append(((d / "evaluacion_rag_2000-01-01.json").read_bytes(),
                        (d / "evaluacion_rag_2000-01-01.csv").read_bytes()))
    assert salidas[0] == salidas[1]
    informe = json.loads(salidas[0][0])
    o = informe["oficial_nucleo_documental"]
    for k in ("recall_at_k", "precision_cita", "abstencion_correcta", "afirmaciones_no_soportadas"):
        assert {"numerador", "denominador"} <= set(o[k]), k
    assert "mrr" in o and informe["version_nucleo"] == 1
    assert informe["configuracion"]["remoto"] == "deshabilitado"


def test_evaluacion_comando_falla_con_conjunto_invalido(tmp_path, monkeypatch, conjunto):
    for v in VARS:
        monkeypatch.setenv(v, os.environ.get(v, ""))
    c = copy.deepcopy(conjunto)
    c["nucleo_fijo"][0]["q"] = "cambiada sin subir versión"
    malo = tmp_path / "malo.json"
    malo.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    salida = tmp_path / "out"
    assert _cargar_comando().main(["--conjunto", str(malo), "--salida", str(salida)]) == 2
    assert not salida.exists()
