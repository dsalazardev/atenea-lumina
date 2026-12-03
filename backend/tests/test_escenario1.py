"""Escenario 1 · Comprender y responder (casos 1.1, 1.2 y 1.3 de docs/PRUEBAS.md)."""
from __future__ import annotations

from app.llm import Redaccion, validar_salida


def _chat(client, mensaje):
    r = client.post("/chat", json={"mensaje": mensaje})
    assert r.status_code == 200, r.text
    return r.json()


def test_caso_1_1_plazo_homologacion(client):
    d = _chat(client, "¿Cuántos días hábiles tengo para solicitar la homologación?")
    texto = d["respuesta"].lower()
    assert d["abstenida"] is False
    assert d["citas"][0]["doc_id"] == "D02"
    assert "quince" in texto or "15" in texto
    assert "diez" not in texto and "veinte" not in texto


def test_caso_1_2_certificado(client):
    d = _chat(client, "¿Cuánto tarda la emisión de un certificado de estudios?")
    assert d["abstenida"] is False
    assert d["citas"][0]["doc_id"] == "D09"
    assert "cinco" in d["respuesta"].lower() or "5" in d["respuesta"]


def test_caso_1_3_inscripcion(client):
    # D08 dice "entre el 12 y el 23 de enero de 2026": se comparan las dos partes por separado.
    d = _chat(client, "¿En qué fechas es la inscripción ordinaria de asignaturas?")
    assert d["abstenida"] is False
    assert d["citas"][0]["doc_id"] == "D08"
    assert "12" in d["respuesta"] and "23 de enero de 2026" in d["respuesta"]


def test_cita_inventada_por_el_modelo_no_se_devuelve(client):
    orq = client.app.state.orq
    orq.llm.redactar = lambda q, f: Redaccion("Según [D99] tienes quince días hábiles.", "local", "falso", 1, False, "regla_local")
    d = _chat(client, "¿Cuántos días hábiles tengo para solicitar la homologación?")
    assert [c["doc_id"] for c in d["citas"]] == ["D02"]
    assert "D99" not in d["respuesta"]


def test_cifra_inventada_por_el_modelo_provoca_abstencion(client):
    orq = client.app.state.orq
    orq.llm.redactar = lambda q, f: Redaccion("Tienes veinte días hábiles.", "local", "falso", 1, False, "regla_local")
    d = _chat(client, "¿Cuántos días hábiles tengo para solicitar la homologación?")
    assert d["abstenida"] is True and d["citas"] == []
    assert d["motivo_abstencion"] == "dato_no_soportado"


def test_validar_salida_del_modelo():
    frase = "Las solicitudes deben presentarse dentro de los quince días hábiles."
    assert validar_salida("Tienes 15 días hábiles para solicitarla.", frase) == (True, "ok")
    assert validar_salida("Tienes veinte días hábiles.", frase)[0] is False
    assert validar_salida("Según [D02], quince días.", frase) == (False, "cita_del_modelo")
    assert validar_salida("Debes presentarla pronto.", frase) == (False, "cifra_omitida")


def test_traza_de_consulta_respondida(client):
    d = _chat(client, "¿Cuánto tarda la emisión de un certificado de estudios?")
    t = client.get(f"/trace/{d['traza_id']}").json()
    assert len(t["recuperaciones"]) == 4
    assert t["citas"][0]["doc_id"] == "D09"
    assert {p["nodo"] for p in t["pasos"]} >= {"recuperar", "gate", "generar", "filtro_salida", "citar"}
    assert t["inferencias"] and t["inferencias"][0]["modelo"] == "extractivo"


def test_errores_de_entrada(client):
    r = client.post("/chat", json={"mensaje": "   "})
    assert r.status_code == 400 and r.json()["codigo"] == "mensaje_vacio"
    r = client.post("/chat", json={"mensaje": "a" * 501})
    assert r.status_code == 400 and r.json()["codigo"] == "mensaje_largo"
    r = client.post("/chat", json={})
    assert r.status_code == 422 and r.json()["codigo"] == "validacion"
    assert client.get("/trace/no-existe").status_code == 404


def test_health_sin_modelo_es_degradado(client):
    h = client.get("/health").json()
    assert h["status"] == "degradado"
    assert h["router"] == "local_only"
    assert h["proveedores"]["local"]["modelo"] == "extractivo"
    assert h["proveedores"]["remoto"]["estado"] == "deshabilitado"
    assert h["recuperacion"]["documentos"] == 12 and h["recuperacion"]["fragmentos"] == 24
    assert h["frontend"] in ("dist", "legacy")


def test_sin_swagger_ni_cdn(client):
    assert client.get("/docs").status_code == 404
    r = client.get("/")
    assert r.status_code == 200
    assert "http://" not in r.text and "https://" not in r.text
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-request-id"]
    assert client.get("/health").headers["cache-control"] == "no-store"
