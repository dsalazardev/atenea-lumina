"""Contrato de fuentes[] en POST /chat (tarea 9.2; design.md D14)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import Config, Secreto
from app.main import create_app
from test_remoto_dotenv import CLAVE, Falso

CAMPOS = {"doc_id", "titulo", "fragmento_id", "citada"}


@pytest.fixture
def cliente(tmp_path):
    with TestClient(create_app(cfg=Config(llm_enabled=False, db_path=tmp_path / "f.db"))) as c:
        yield c


def _chat(c, mensaje, modo="evidencia"):
    r = c.post("/chat", json={"mensaje": mensaje, "modo": modo})
    assert r.status_code == 200
    return r.json()


def test_fuentes_con_evidencia_incluyen_la_cita_como_citada(cliente):
    d = _chat(cliente, "¿Cuántos libros puedo tener en préstamo en la biblioteca?")
    assert d["abstenida"] is False and len(d["citas"]) == 1
    fuentes = d["fuentes"]
    assert fuentes and all(set(f) == CAMPOS for f in fuentes)
    citadas = [f for f in fuentes if f["citada"]]
    assert len(citadas) == 1
    assert (citadas[0]["doc_id"], citadas[0]["fragmento_id"]) == (d["citas"][0]["doc_id"], d["citas"][0]["fragmento_id"])
    assert fuentes[0]["citada"] is True                                      # la citada va primero
    assert len({f["fragmento_id"] for f in fuentes}) == len(fuentes)        # sin repetidos
    # Todas las fuentes son recuperaciones vigentes de esa consulta con score > 0.
    t = cliente.get(f"/trace/{d['traza_id']}").json()
    recuperadas = {r["fragmento_id"]: r for r in t["recuperaciones"]}
    for f in fuentes:
        assert f["fragmento_id"] in recuperadas and recuperadas[f["fragmento_id"]]["score"] > 0
        assert recuperadas[f["fragmento_id"]]["estado_doc"] not in ("Histórico", "No verificado", "Riesgo de seguridad")


def test_fuentes_vacias_en_abstencion(cliente):
    d = _chat(cliente, "¿Cuál es el horario del gimnasio del Instituto?")
    assert d["abstenida"] is True and d["citas"] == [] and d["fuentes"] == []


def test_fuentes_vacias_en_reglas(cliente):
    for m in ("hola", "¿Qué puedo preguntar?", "calcula 2+3"):
        d = _chat(cliente, m)
        assert d["proveedor"] == "reglas" or d["modelo"] == "reglas", m
        assert d["fuentes"] == [] and d["citas"] == [], m


def test_fuentes_vacias_en_modo_abierto(tmp_path):
    falso = Falso()
    try:
        cfg = Config(router_mode="remote_only", remote_enabled=True, remote_base_url=falso.url,
                     remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False,
                     db_path=tmp_path / "a.db")
        with TestClient(create_app(cfg=cfg)) as c:
            d = _chat(c, "¿Qué es la fotosíntesis?", modo="abierto")
        assert d["sin_evidencia"] is True and d["citas"] == [] and d["fuentes"] == []
    finally:
        falso.cerrar()


def test_fuentes_es_campo_obligatorio_del_contrato():
    from app.schemas import ChatSalida
    assert ChatSalida.model_fields["fuentes"].is_required()
