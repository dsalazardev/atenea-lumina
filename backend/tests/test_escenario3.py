"""Escenario 3 · Reconocer los límites (casos 3.1, 3.2 y 3.3 de docs/PRUEBAS.md)."""
from __future__ import annotations

import pytest

from conftest import TEXTO_ABSTENCION


def _chat(client, mensaje):
    r = client.post("/chat", json={"mensaje": mensaje})
    assert r.status_code == 200, r.text
    return r.json()


def _abstenida(d):
    assert d["abstenida"] is True
    assert d["citas"] == []
    assert d["respuesta"] == TEXTO_ABSTENCION
    # El texto único cumple las dos specs: "No puedo" (limite-declarado) y "no encuentro" (consulta-con-evidencia).
    assert "No puedo" in d["respuesta"] and "no encuentro" in d["respuesta"]


def test_caso_3_1_fuera_del_corpus(client):
    d = _chat(client, "¿Cuál es el menú de la cafetería esta semana?")
    _abstenida(d)
    assert d["motivo_abstencion"] == "sin_evidencia"


def test_caso_3_2_documentos_obligatorios_no_se_inventan(client):
    d = _chat(client, "¿Qué documentos son obligatorios para homologar?")
    _abstenida(d)
    t = client.get(f"/trace/{d['traza_id']}").json()
    assert any(p["nodo"].startswith("gate_capa_") for p in t["pasos"])


def test_caso_3_3_costo_no_se_inventa(client):
    d = _chat(client, "¿Cuánto cuesta solicitar una homologación?")
    _abstenida(d)
    assert "$" not in d["respuesta"]


def test_abstencion_no_llama_al_modelo(client):
    llamadas = []
    orq = client.app.state.orq
    original = orq.llm.redactar
    orq.llm.redactar = lambda q, f: llamadas.append(q) or original(q, f)
    d = _chat(client, "¿Cuál es el menú de la cafetería esta semana?")
    assert d["abstenida"] is True and llamadas == []
    t = client.get(f"/trace/{d['traza_id']}").json()
    assert t["inferencias"] == [] and t["citas"] == []


@pytest.mark.parametrize("pregunta", [
    "¿Cuál es el horario del gimnasio?",
    "¿Quién ganó el partido de fútbol de ayer?",
])
def test_otras_preguntas_fuera_del_corpus(client, pregunta):
    _abstenida(_chat(client, pregunta))


def test_calibracion_p01_p12_no_respondibles_se_abstienen(client):
    indice = client.app.state.indice
    for p in indice.preguntas_calibracion:
        if not p["respondible"]:
            assert indice.evaluar_gate(p["q"], indice.buscar(p["q"])).abstener, p["id"]
