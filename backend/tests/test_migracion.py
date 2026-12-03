"""Migración aditiva de consultas.modo (tarea 5.2)."""
from __future__ import annotations

import sqlite3

from fastapi.testclient import TestClient

from app.config import Config
from app.main import create_app

ESQUEMA_ANTERIOR = """
CREATE TABLE consultas (
    id TEXT PRIMARY KEY, creada_en TEXT NOT NULL, texto_hash TEXT NOT NULL, estado TEXT NOT NULL,
    respuesta_redactada TEXT, abstenida INTEGER NOT NULL DEFAULT 0, motivo TEXT, proveedor TEXT, modelo TEXT,
    latencia_ms INTEGER
);
INSERT INTO consultas (id, creada_en, texto_hash, estado) VALUES ('0123456789abcdef0123456789abcdef', '2026-12-02T00:00:00+00:00', 'h', 'respondida');
"""


def test_migracion_base_anterior_se_abre_y_guarda_el_modo(tmp_path):
    ruta = tmp_path / "anterior.db"
    con = sqlite3.connect(ruta)
    con.executescript(ESQUEMA_ANTERIOR)
    con.commit()
    con.close()

    with TestClient(create_app(cfg=Config(db_path=ruta, llm_enabled=False))) as c:
        assert c.get("/health").json()["sqlite"] == "ok"
        ids = {}
        for modo in ("evidencia", "abierto"):
            ids[modo] = c.post("/chat", json={"mensaje": "¿Cuál es la capital de Francia?", "modo": modo}).json()[
                "traza_id"]
        assert c.get(f"/trace/{ids['abierto']}").json()["modo"] == "abierto"
        assert c.get("/trace/0123456789abcdef0123456789abcdef").json()["modo"] is None  # fila previa intacta

    con = sqlite3.connect(ruta)
    columnas = [r[1] for r in con.execute("PRAGMA table_info(consultas)")]
    filas = dict(con.execute("SELECT id, modo FROM consultas").fetchall())
    con.close()
    assert "modo" in columnas
    assert filas["0123456789abcdef0123456789abcdef"] is None and filas[ids["evidencia"]] == "evidencia" and filas[ids["abierto"]] == "abierto"


def test_migracion_es_idempotente(tmp_path):
    ruta = tmp_path / "nueva.db"
    for _ in range(2):
        with TestClient(create_app(cfg=Config(db_path=ruta, llm_enabled=False))) as c:
            assert c.get("/health").status_code == 200
