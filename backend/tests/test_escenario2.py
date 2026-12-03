"""Escenario 2 · De la respuesta a la acción (casos 2.1, 2.2 y 2.3 de docs/PRUEBAS.md)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _decidir(client, d, decision):
    return client.post("/aprobar", json={"consulta_id": d["consulta_id"], "aprobacion_id": d["aprobacion_id"],
                                         "decision": decision})


def test_caso_2_1_propuesta_sin_ejecucion(client, propuesta):
    assert propuesta["aprobacion_id"]
    assert "BORRADOR" in propuesta["respuesta"]
    assert propuesta["accion_propuesta"]["herramienta"] == "redactar_correo"
    t = client.get(f"/trace/{propuesta['consulta_id']}").json()
    assert not any(p["nodo"] == "ejecutar" for p in t["pasos"])
    assert t["aprobaciones"][0]["estado"] == "pendiente"


def test_caso_2_2_denegar_no_ejecuta(client, propuesta):
    r = _decidir(client, propuesta, "denegar")
    assert r.status_code == 200
    assert r.json()["estado"] == "denegada" and r.json()["resultado"] is None
    t = client.get(f"/trace/{propuesta['consulta_id']}").json()
    assert t["aprobaciones"][0]["decision"] == "denegar"
    assert not any(p["nodo"] == "ejecutar" for p in t["pasos"])


def test_caso_2_3_aprobar_ejecuta_y_traza(client, propuesta):
    r = _decidir(client, propuesta, "aprobar")
    assert r.status_code == 200
    assert r.json()["estado"] == "ejecutada"
    assert r.json()["resultado"].startswith("BORRADOR (no enviado)")
    t = client.get(f"/trace/{propuesta['consulta_id']}").json()
    assert t["aprobaciones"][0]["decision"] == "aprobar"
    assert any(p["nodo"] == "ejecutar" and p["herramienta"] == "redactar_correo" for p in t["pasos"])


def test_segunda_decision_es_409(client, propuesta):
    assert _decidir(client, propuesta, "denegar").status_code == 200
    r = _decidir(client, propuesta, "aprobar")
    assert r.status_code == 409 and r.json()["codigo"] == "solicitud_no_pendiente"


def test_aprobacion_vencida_expira_y_no_ejecuta(client, propuesta):
    vieja = (datetime.now(timezone.utc) - timedelta(minutes=11)).isoformat(timespec="seconds")
    with client.app.state.db.conexion() as con:
        con.execute("UPDATE aprobaciones SET creada_en=? WHERE id=?", (vieja, propuesta["aprobacion_id"]))
    r = _decidir(client, propuesta, "aprobar")
    assert r.status_code == 409
    t = client.get(f"/trace/{propuesta['consulta_id']}").json()
    assert t["aprobaciones"][0]["estado"] == "expirada"
    assert not any(p["nodo"] == "ejecutar" for p in t["pasos"])


def test_errores_de_aprobacion(client, propuesta):
    r = _decidir(client, propuesta, "tal vez")
    assert r.status_code == 422 and r.json()["codigo"] == "decision_invalida"
    r = client.post("/aprobar", json={"consulta_id": propuesta["consulta_id"], "aprobacion_id": "x", "decision": "aprobar"})
    assert r.status_code == 404 and r.json()["codigo"] == "solicitud_no_encontrada"


def test_correo_no_se_guarda_en_sqlite(client, propuesta):
    _decidir(client, propuesta, "aprobar")
    with client.app.state.db.conexion() as con:
        volcado = "\n".join(str(tuple(f)) for tabla in ("consultas", "pasos")
                            for f in con.execute(f"SELECT * FROM {tabla}").fetchall())
    assert "secretaria@horizonte.example" not in volcado


def test_calcular_por_reglas(client):
    d = client.post("/chat", json={"mensaje": "Calcula (18 + 7) * 12 / 5"}).json()
    assert d["respuesta"] == "Resultado: 60" and d["requiere_aprobacion"] is False
