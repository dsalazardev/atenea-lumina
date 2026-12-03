"""Filtro de salida ampliado (tarea 4.1 de atenea-producto-confiable; spec respuesta-con-evidencia).

La redacción del modelo se simula; la recuperación es la real. D02-S2 dice «quince días hábiles».
"""
from __future__ import annotations

from app.llm import Redaccion
from app.rag import datos_no_soportados

PLAZO = "¿Cuántos días hábiles tengo para solicitar la homologación?"
INSCRIPCION = "¿En qué fechas es la inscripción ordinaria de asignaturas?"


def _modelo_dice(client, texto: str) -> None:
    client.app.state.orq.llm.redactar = lambda q, f: Redaccion(texto, "local", "falso", 1, False, "regla_local")


def _filtro(client, traza_id: str) -> str:
    pasos = client.get(f"/trace/{traza_id}").json()["pasos"]
    return next(p["resultado"] for p in pasos if p["nodo"] == "filtro_salida")


def test_filtro_cifra_distinta_veinte_frente_a_quince(client):
    _modelo_dice(client, "Tienes 20 días hábiles para solicitarla.")
    d = client.post("/chat", json={"mensaje": PLAZO}).json()
    assert d["abstenida"] is True and d["motivo_abstencion"] == "dato_no_soportado"
    assert "20" not in d["respuesta"] and d["citas"] == []
    assert _filtro(client, d["traza_id"]) == "no soportado por el fragmento: cifra"


def test_filtro_fecha_sin_soporte_30_de_marzo(client):
    _modelo_dice(client, "Puedes solicitarla hasta el 30 de marzo.")
    d = client.post("/chat", json={"mensaje": PLAZO}).json()
    assert d["abstenida"] is True and d["motivo_abstencion"] == "dato_no_soportado"
    assert "marzo" not in d["respuesta"]
    assert "mes" in _filtro(client, d["traza_id"])


def test_filtro_mes_sin_cifra(client):
    _modelo_dice(client, "La inscripción ordinaria es en febrero desde el portal académico.")
    d = client.post("/chat", json={"mensaje": INSCRIPCION}).json()
    assert d["abstenida"] is True and d["motivo_abstencion"] == "dato_no_soportado"
    assert _filtro(client, d["traza_id"]) == "no soportado por el fragmento: mes"


def test_filtro_anio_sin_soporte(client):
    _modelo_dice(client, "Es entre el 12 y el 23 de enero de 2027.")
    d = client.post("/chat", json={"mensaje": INSCRIPCION}).json()
    assert d["abstenida"] is True and d["motivo_abstencion"] == "dato_no_soportado"
    assert "anio" in _filtro(client, d["traza_id"])


def test_filtro_quince_en_digitos_se_acepta(client):
    _modelo_dice(client, "Tienes 15 días hábiles desde el inicio del período académico.")
    d = client.post("/chat", json={"mensaje": PLAZO}).json()
    assert d["abstenida"] is False
    assert d["citas"][0]["fragmento_id"] == "D02-S2"
    assert _filtro(client, d["traza_id"]) == "ok"


def test_filtro_elimina_la_mencion_a_d99(client):
    _modelo_dice(client, "Según [D99] tienes quince días hábiles.")
    d = client.post("/chat", json={"mensaje": PLAZO}).json()
    assert d["abstenida"] is False
    assert "D99" not in d["respuesta"]
    assert [c["doc_id"] for c in d["citas"]] == ["D02"]


def test_filtro_titulo_de_otro_documento(client):
    _modelo_dice(client, "Según el Reglamento de biblioteca, tienes quince días hábiles.")
    d = client.post("/chat", json={"mensaje": PLAZO}).json()
    assert d["abstenida"] is True and d["motivo_abstencion"] == "dato_no_soportado"
    assert _filtro(client, d["traza_id"]) == "no soportado por el fragmento: titulo"


def test_filtro_funcion_sin_falsos_positivos():
    fuente = "La inscripción ordinaria para el período 2026-1 se realiza entre el 12 y el 23 de enero de 2026."
    assert datos_no_soportados("Del 12 al 23 de enero de 2026, período 2026-1.", fuente) == set()
    assert datos_no_soportados("Doce y veintitrés de enero.", fuente) == set()
