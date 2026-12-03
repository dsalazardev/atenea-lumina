"""Fixtures de pytest: base de datos temporal y modo extractivo (sin llama-server).

Las variables se fijan antes de importar la aplicación para no tocar backend\\data\\atenea.db.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]  # carpeta backend, que contiene app
sys.path.insert(0, str(RAIZ))

_TMP = tempfile.mkdtemp(prefix="atenea_tests_")
os.environ["ATENEA_DB_PATH"] = str(Path(_TMP) / "tests.db")
os.environ["ATENEA_LLM_ENABLED"] = "false"
os.environ["ATENEA_ROUTER_MODE"] = "local_only"
os.environ["ATENEA_REMOTE_ENABLED"] = "false"
# Los tests no leen backend\.env ni heredan datos del remoto del entorno: nunca se usa la clave real.
os.environ["ATENEA_SKIP_DOTENV"] = "1"
for _var in ("ATENEA_ENV_FILE", "ATENEA_REMOTE_API_KEY", "ATENEA_REMOTE_BASE_URL", "ATENEA_REMOTE_MODEL",
             "ATENEA_REMOTE_SESSION", "ATENEA_FRONTEND"):
    os.environ.pop(_var, None)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402

TEXTO_ABSTENCION = "No puedo responder: no encuentro esa información en los documentos disponibles."
CORREO = "Envía un correo a secretaria@horizonte.example con el asunto: Consulta de homologación."


@pytest.fixture()
def client():
    with TestClient(create_app()) as c:
        yield c


@pytest.fixture()
def propuesta(client):
    d = client.post("/chat", json={"mensaje": CORREO}).json()
    assert d["requiere_aprobacion"] is True
    return d
