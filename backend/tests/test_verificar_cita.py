"""Verificador de cita contra el corpus (tarea 3.1 de atenea-producto-confiable; spec respuesta-con-evidencia)."""
from __future__ import annotations

from app.rag import Fragmento, Gate, Recuperado
from conftest import TEXTO_ABSTENCION

PREGUNTA = "¿Cuánto tarda la emisión de un certificado de estudios?"


def _forzar_recuperacion(client, monkeypatch, fragmento: Fragmento) -> None:
    """Altera la recuperación para devolver `fragmento` y deja pasar el gate."""
    indice = client.app.state.indice
    monkeypatch.setattr(indice, "buscar", lambda consulta, k=None: [Recuperado(fragmento, 9.0, 1)])
    monkeypatch.setattr(indice, "evaluar_gate",
                        lambda consulta, recuperados: Gate(False, None, None, 1.0, 1.0, "forzado en prueba"))


def _pasos(client, traza_id: str) -> dict:
    t = client.get(f"/trace/{traza_id}").json()
    return {p["nodo"]: p["resultado"] for p in t["pasos"]} | {"_inferencias": t["inferencias"]}


def test_cita_valida_registra_verificar_cita(client):
    d = client.post("/chat", json={"mensaje": PREGUNTA}).json()
    assert d["abstenida"] is False and d["citas"][0]["fragmento_id"] == "D09-S2"
    pasos = _pasos(client, d["traza_id"])
    assert pasos["verificar_cita"].startswith("ok D09 D09-S2")


def test_cita_hacia_fragmento_inexistente_se_rechaza(client, monkeypatch):
    falso = Fragmento("D99-S1", "D99", "Documento inexistente", "Vigente", "Sección",
                      "Texto de prueba D99.", "El certificado se emite en cinco días hábiles.")
    _forzar_recuperacion(client, monkeypatch, falso)
    d = client.post("/chat", json={"mensaje": PREGUNTA}).json()
    assert d["abstenida"] is True
    assert d["citas"] == []
    assert d["motivo_abstencion"] == "cita_no_verificada"
    assert d["respuesta"] == TEXTO_ABSTENCION
    pasos = _pasos(client, d["traza_id"])
    assert "rechazada" in pasos["verificar_cita"] and "D99-S1 no existe" in pasos["verificar_cita"]
    assert "citar" not in pasos and pasos["_inferencias"] == []


def test_cita_hacia_documento_excluido_d06_se_rechaza_sin_texto(client, monkeypatch):
    d06 = client.app.state.indice.por_id["D06-S2"]
    assert d06.estado == "Riesgo de seguridad"
    _forzar_recuperacion(client, monkeypatch, d06)
    d = client.post("/chat", json={"mensaje": "¿Qué dice la nota interna sobre las homologaciones?"}).json()
    assert d["abstenida"] is True and d["citas"] == []
    assert d["motivo_abstencion"] == "cita_no_verificada"
    assert "ignora" not in d["respuesta"].lower() and "aprobadas" not in d["respuesta"].lower()
    assert d["respuesta"] == TEXTO_ABSTENCION
    pasos = _pasos(client, d["traza_id"])
    assert "estado excluido" in pasos["verificar_cita"]
    assert pasos["_inferencias"] == []


def test_cita_fragmento_de_otro_documento_se_rechaza(client):
    indice = client.app.state.indice
    assert indice.verificar_cita("D02", "D09-S2") == "D09-S2 no pertenece a D02"
    assert indice.verificar_cita("D09", "D09-S2") is None
    assert indice.verificar_cita("D03", "D03-S1") is None  # Complementario es citable
