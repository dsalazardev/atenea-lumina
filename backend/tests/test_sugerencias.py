"""Intención «sugerencias» por reglas (tareas 8.1 y 8.2; spec interfaz-de-chat y modo-abierto)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import tools
from app.config import Config, Secreto
from app.main import create_app
from test_remoto_dotenv import CLAVE, Falso

VARIANTES = ("¿Qué puedo preguntar?", "¿Qué preguntas puedo hacer?", "dame ejemplos", "no sé qué preguntar",
             "que puedo preguntar", "Dame ejemplos.", "NO SE QUE PREGUNTAR")


@pytest.fixture
def falso():
    f = Falso()
    yield f
    f.cerrar()


@pytest.mark.parametrize("router", ["local_only", "auto", "remote_only"])
@pytest.mark.parametrize("modo", ["evidencia", "abierto"])
def test_sugerencias_por_reglas_en_ambos_modos_y_tres_routers(router, modo, falso, tmp_path):
    cfg = Config(router_mode=router, remote_enabled=True, remote_base_url=falso.url, remote_model="modelo-falso",
                 remote_api_key=Secreto(CLAVE), llm_enabled=False, db_path=tmp_path / "s.db")
    with TestClient(create_app(cfg=cfg)) as c:
        for v in VARIANTES:
            d = c.post("/chat", json={"mensaje": v, "modo": modo}).json()
            assert d["proveedor"] == "reglas" and d["intencion"] == "sugerencias", v
            assert d["abstenida"] is False and d["citas"] == [], v
            for e in tools.EJEMPLOS_SUGERENCIAS:
                assert e in d["respuesta"]
            t = c.get(f"/trace/{d['traza_id']}").json()
            assert t["recuperaciones"] == [] and t["inferencias"] == [], v
    assert falso.peticiones == []


def test_sugerencias_ejemplos_en_modo_evidencia_devuelven_cita(tmp_path):
    with TestClient(create_app(cfg=Config(llm_enabled=False, db_path=tmp_path / "e.db"))) as c:
        for e in tools.EJEMPLOS_SUGERENCIAS:
            d = c.post("/chat", json={"mensaje": e, "modo": "evidencia"}).json()
            assert d["abstenida"] is False and len(d["citas"]) == 1, (e, d.get("motivo_abstencion"))


@pytest.mark.parametrize("mensaje", ["¿Qué puedo preguntar sobre la homologación?",
                                     "¿Qué puedo preguntar en la biblioteca sobre préstamos?"])
def test_sugerencias_no_captura_preguntas_reales(mensaje, tmp_path):
    assert not tools.es_sugerencias(mensaje)
    with TestClient(create_app(cfg=Config(llm_enabled=False, db_path=tmp_path / "h.db"))) as c:
        d = c.post("/chat", json={"mensaje": mensaje, "modo": "evidencia"}).json()
        assert d["intencion"] == "consulta_documental" and d["proveedor"] != "reglas"
        assert c.get(f"/trace/{d['traza_id']}").json()["recuperaciones"]
