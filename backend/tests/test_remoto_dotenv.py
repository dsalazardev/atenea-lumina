"""Carga de .env y proveedor remoto del modo abierto.

Ningún test usa la clave real: el remoto es un servidor HTTP falso en 127.0.0.1 y la clave es un valor
aleatorio de prueba. Cada test restaura os.environ al terminar.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config as config_mod
from app.config import Config, Secreto, cargar
from app.llm import Redaccion
from app.main import create_app
from app.remote import ProveedorRemoto, codigo_http

from conftest import TEXTO_ABSTENCION

CLAVE = "sk-prueba-" + uuid.uuid4().hex  # valor de prueba; no es una credencial
from app.config import TEXTO_ABIERTO_NO_DISPONIBLE as TEXTO_NO_DISPONIBLE  # noqa: E402
VARS = ("ATENEA_ENV_FILE", "ATENEA_SKIP_DOTENV", "ATENEA_ROUTER_MODE", "ATENEA_REMOTE_ENABLED",
        "ATENEA_REMOTE_BASE_URL", "ATENEA_REMOTE_MODEL", "ATENEA_REMOTE_API_KEY", "ATENEA_REMOTE_SESSION",
        "ATENEA_REMOTE_TIMEOUT_S", "ATENEA_TOP_K", "ATENEA_LLM_MAX_TOKENS", "ATENEA_LOCAL_MODEL")


@pytest.fixture()
def entorno():
    """Copia de os.environ que se restaura al final del test."""
    copia = dict(os.environ)
    yield os.environ
    os.environ.clear()
    os.environ.update(copia)


def _limpiar(env):
    for v in VARS:
        env.pop(v, None)


def _escribir_env(tmp_path: Path, lineas: dict[str, str]) -> Path:
    ruta = tmp_path / "prueba.env"
    ruta.write_text("".join(f"{k}={v}\n" for k, v in lineas.items()), encoding="utf-8")
    return ruta


# ------------------------------------------------------------------ carga de .env
def test_env_file_se_carga(entorno, tmp_path):
    _limpiar(entorno)
    entorno["ATENEA_ENV_FILE"] = str(_escribir_env(tmp_path, {
        "ATENEA_TOP_K": "7", "ATENEA_REMOTE_MODEL": "modelo-de-prueba", "ATENEA_REMOTE_ENABLED": "true",
        "ATENEA_REMOTE_API_KEY": CLAVE,
    }))
    cfg = cargar()
    assert cfg.top_k == 7 and cfg.remote_model == "modelo-de-prueba" and cfg.remote_enabled is True
    assert cfg.remote_api_key.revelar() == CLAVE


def test_variable_del_proceso_gana_al_env(entorno, tmp_path):
    _limpiar(entorno)
    entorno["ATENEA_ENV_FILE"] = str(_escribir_env(tmp_path, {"ATENEA_TOP_K": "7", "ATENEA_LOCAL_MODEL": "del-env"}))
    entorno["ATENEA_TOP_K"] = "3"
    cfg = cargar()
    assert cfg.top_k == 3                    # proceso > .env
    assert cfg.local_model == "del-env"      # .env > valor por defecto


def test_valores_por_defecto_sin_env(entorno, tmp_path):
    _limpiar(entorno)
    entorno["ATENEA_ENV_FILE"] = str(tmp_path / "no_existe.env")
    cfg = cargar()  # no falla si el archivo no existe
    assert cfg.router_mode == "local_only" and cfg.remote_enabled is False
    assert cfg.top_k == 4 and not cfg.remote_api_key and cfg.remoto_configurado is False
    assert cfg.remote_timeout_s == 20.0


def test_skip_dotenv(entorno, tmp_path):
    _limpiar(entorno)
    entorno["ATENEA_ENV_FILE"] = str(_escribir_env(tmp_path, {"ATENEA_TOP_K": "9"}))
    entorno["ATENEA_SKIP_DOTENV"] = "1"
    assert config_mod.cargar_dotenv() is None
    assert cargar().top_k == 4 and "ATENEA_TOP_K" not in os.environ


def test_ruta_relativa_de_db_se_resuelve_contra_backend(entorno):
    entorno["ATENEA_DB_PATH"] = "data/otra.db"
    assert Config().db_path == config_mod.RAIZ / "data" / "otra.db"


def test_la_clave_no_aparece_en_repr(entorno):
    cfg = Config(remote_api_key=Secreto(CLAVE), remote_session="sesion-secreta")
    for texto in (repr(cfg), str(cfg), repr(cfg.remote_api_key), str(cfg.remote_api_key), f"{cfg.remote_api_key}"):
        assert CLAVE not in texto and "sesion-secreta" not in texto
    assert "***" in repr(cfg.remote_api_key)


# ------------------------------------------------------------------ estado del remoto
def _cfg(**kw) -> Config:
    base = dict(remote_enabled=True, router_mode="auto", remote_base_url="http://127.0.0.1:9/v1",
                remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False)
    base.update(kw)
    return Config(**base)


@pytest.mark.parametrize("kw,estado", [
    ({"remote_enabled": False}, "deshabilitado"),
    ({"router_mode": "local_only"}, "deshabilitado"),
    ({"remote_api_key": Secreto("")}, "no_configurado"),
    ({"remote_api_key": Secreto(None)}, "no_configurado"),
    ({"remote_base_url": ""}, "no_configurado"),
    ({}, "ok"),
])
def test_estado_del_remoto(kw, estado):
    r = ProveedorRemoto(_cfg(**kw))
    assert r.estado()["estado"] == estado
    assert CLAVE not in json.dumps(r.estado())


def test_remote_enabled_ausente_es_deshabilitado(entorno):
    _limpiar(entorno)
    entorno["ATENEA_SKIP_DOTENV"] = "1"
    entorno["ATENEA_REMOTE_API_KEY"] = CLAVE
    entorno["ATENEA_ROUTER_MODE"] = "auto"
    assert ProveedorRemoto(cargar()).estado()["estado"] == "deshabilitado"


def test_sin_clave_no_se_llama(monkeypatch):
    r = ProveedorRemoto(_cfg(remote_api_key=Secreto("")))
    monkeypatch.setattr(r, "_enviar", lambda *a, **k: pytest.fail("sin clave no se llama al remoto"))
    red = r.conversar("¿Cuál es la capital de Francia?")
    assert red.texto == "" and red.motivo == "remoto_no_configurado"


@pytest.mark.parametrize("status,codigo", [(401, "remoto_auth"), (403, "remoto_auth"), (429, "remoto_limite"),
                                           (500, "remoto_error"), (503, "remoto_error")])
def test_mapeo_de_errores_http(status, codigo):
    assert codigo_http(status) == codigo


# ------------------------------------------------------------------ servidor remoto falso
class Falso:
    """Servidor OpenAI-compatible mínimo. Guarda cabeceras y cuerpos para inspeccionarlos."""

    def __init__(self):
        self.status = 200
        self.texto = "La capital de Francia es París."
        self.finish_reason = "stop"
        self.demora = 0.0
        self.peticiones: list[dict] = []
        falso = self

        class Manejador(BaseHTTPRequestHandler):
            def do_POST(self):
                largo = int(self.headers.get("Content-Length", 0))
                cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
                falso.peticiones.append({"ruta": self.path, "cabeceras": dict(self.headers), "cuerpo": cuerpo})
                if falso.demora:
                    time.sleep(falso.demora)
                if falso.status == 200:
                    datos = json.dumps({"choices": [{"message": {"role": "assistant", "content": falso.texto},
                                                     "finish_reason": falso.finish_reason}]})
                else:
                    datos = json.dumps({"error": {"message": f"fallo {falso.status}"}})
                try:
                    self.send_response(falso.status)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(datos.encode("utf-8"))
                except OSError:
                    pass  # el cliente ya cortó por timeout

            def log_message(self, *a):
                pass

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.servidor.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.servidor.server_address[1]}/v1"
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def cerrar(self):
        self.servidor.shutdown()
        self.servidor.server_close()


@pytest.fixture()
def falso():
    f = Falso()
    yield f
    f.cerrar()


@pytest.fixture()
def app_remota(falso):
    """auto contra el servidor falso, con el local apagado (llm_enabled=False)."""
    cfg = _cfg(remote_base_url=falso.url, remote_timeout_s=0.5)
    with TestClient(create_app(cfg=cfg)) as c:
        yield c


@pytest.fixture()
def app_remote_only(falso):
    """remote_only contra el servidor falso. El local se simula disponible para comprobar que nunca se llama."""
    cfg = _cfg(remote_base_url=falso.url, remote_timeout_s=0.5, router_mode="remote_only")
    with TestClient(create_app(cfg=cfg)) as c:
        c.app.state.orq.llm.conversar_libre = lambda q: pytest.fail("remote_only nunca llama al local")
        yield c


def _chat(client, mensaje, modo="abierto"):
    r = client.post("/chat", json={"mensaje": mensaje, "modo": modo})
    assert r.status_code == 200, r.text
    return r.json()


def _local_falso(client, texto="Respuesta del modelo local."):
    client.app.state.orq.llm.conversar_libre = lambda q: Redaccion(texto, "local", "qwen-falso", 3, False,
                                                                   "modo_abierto")


def test_abierto_usa_el_remoto_con_cabeceras_correctas(app_remote_only, falso):
    client = app_remote_only
    d = _chat(client, "¿Cuál es la capital de Francia? Mi número es 300 555 0199")
    assert d["respuesta"] == "La capital de Francia es París."
    assert d["proveedor"] == "remoto" and d["modelo"] == "modelo-falso"
    assert d["sin_evidencia"] is True and d["citas"] == [] and d["intencion"] == "abierto"
    assert len(falso.peticiones) == 1  # un solo intento
    p = falso.peticiones[0]
    assert p["ruta"] == "/v1/chat/completions"
    cab = {k.lower(): v for k, v in p["cabeceras"].items()}
    assert cab["authorization"] == f"Bearer {CLAVE}" and cab["x-opencode-session"]
    assert cab["user-agent"] == "ATENEA-Lumina/1.1"  # ARQUITECTURA §8.1
    mensajes = p["cuerpo"]["messages"]
    assert [m["role"] for m in mensajes] == ["system", "user"] and p["cuerpo"]["model"] == "modelo-falso"
    # Solo la pregunta, con el teléfono oculto; ningún documento ni fragmento del corpus.
    assert "300 555 0199" not in json.dumps(p["cuerpo"]) and "[telefono]" in mensajes[1]["content"]
    assert "D0" not in json.dumps(p["cuerpo"]) and "FRASE" not in json.dumps(p["cuerpo"])


def test_sesion_configurada_se_envia(falso):
    r = ProveedorRemoto(_cfg(remote_base_url=falso.url, remote_session="sesion-fija"))
    assert r.conversar("¿Qué es la fotosíntesis?").texto
    assert {k.lower(): v for k, v in falso.peticiones[0]["cabeceras"].items()}["x-opencode-session"] == "sesion-fija"


@pytest.mark.parametrize("status,codigo", [(401, "remoto_auth"), (429, "remoto_limite"), (500, "remoto_error"),
                                           (503, "remoto_error")])
def test_remote_only_fallo_remoto_da_mensaje_controlado_sin_local(app_remote_only, falso, status, codigo):
    d = _chat(app_remote_only, "¿Cuál es la capital de Francia?")
    falso.status = status
    d = _chat(app_remote_only, "¿Qué es la fotosíntesis?")
    # El remoto respondió con error: se informa su modelo y el código, no «no_disponible».
    assert d["respuesta"] == TEXTO_NO_DISPONIBLE and d["modelo"] == "modelo-falso"
    assert d["proveedor"] == "remoto" and d["motivo_proveedor"] == codigo and d["desenlace"] == "remoto_error"
    assert d["sin_evidencia"] is True and d["citas"] == []
    assert len(falso.peticiones) == 2  # una por consulta, sin reintento
    t = app_remote_only.get(f"/trace/{d['traza_id']}").json()
    assert [(i["proveedor"], i["error_codigo"]) for i in t["inferencias"]] == [("remoto", codigo)]
    h = app_remote_only.get("/health").json()["proveedores"]["remoto"]
    assert h["estado"] == "error" and h["ultimo_error"] == codigo


def test_remote_only_timeout_da_mensaje_controlado(app_remote_only, falso):
    falso.demora = 1.5
    d = _chat(app_remote_only, "¿Cuál es la capital de Francia?")
    assert d["respuesta"] == TEXTO_NO_DISPONIBLE and d["modelo"] == "modelo-falso"
    assert d["motivo_proveedor"] == "remoto_timeout"
    t = app_remote_only.get(f"/trace/{d['traza_id']}").json()
    assert [(i["proveedor"], i["error_codigo"]) for i in t["inferencias"]] == [("remoto", "remoto_timeout")]
    assert len(falso.peticiones) == 1


def test_remote_only_tras_401_no_se_reintenta_ni_llama_al_local(app_remote_only, falso):
    falso.status = 401
    d1 = _chat(app_remote_only, "¿Cuál es la capital de Francia?")
    d2 = _chat(app_remote_only, "¿Qué es la fotosíntesis?")
    assert d1["respuesta"] == d2["respuesta"] == TEXTO_NO_DISPONIBLE
    assert len(falso.peticiones) == 1
    h = app_remote_only.get("/health").json()["proveedores"]["remoto"]
    assert h["estado"] == "error" and h["ultimo_error"] == "remoto_auth"
    t = app_remote_only.get(f"/trace/{d2['traza_id']}").json()
    assert t["inferencias"] == []  # bloqueado: no hay intento ni local ni remoto


def test_auto_remoto_y_local_fallan_mensaje_controlado(app_remota, falso):
    falso.status = 503
    d = _chat(app_remota, "¿Cuál es la capital de Francia?")  # el local está apagado en los tests
    assert d["respuesta"] == TEXTO_NO_DISPONIBLE and d["modelo"] == "modelo-falso"
    assert d["proveedor"] == "remoto" and d["motivo_proveedor"] == "remoto_error" and d["fallback"] is True
    assert d["sin_evidencia"] is True and d["citas"] == []
    t = app_remota.get(f"/trace/{d['traza_id']}").json()
    # auto sin presupuesto: local primero (no disponible) y después el remoto; nunca local tras remoto.
    assert [i["proveedor"] for i in t["inferencias"]] == ["local", "remoto"]


def test_modo_evidencia_nunca_llama_al_remoto(app_remota, falso):
    for pregunta in ("¿Cuál es la capital de Francia?", "¿Cuánto tarda la emisión de un certificado de estudios?",
                     "¿Cuál es el menú de la cafetería esta semana?"):
        d = _chat(app_remota, pregunta, modo="evidencia")
        assert d["proveedor"] != "remoto"
    d = _chat(app_remota, "¿Cuál es la capital de Francia?", modo="evidencia")
    assert d["abstenida"] is True and d["respuesta"] == TEXTO_ABSTENCION
    assert falso.peticiones == []


def test_abierto_con_tema_del_corpus_o_cortesia_no_llama_al_remoto(app_remota, falso):
    d = _chat(app_remota, "¿Cuál es el horario del gimnasio?")
    assert d["abstenida"] is True and d["motivo_abstencion"] == "tema_institucional"
    d = _chat(app_remota, "¿Cuánto tarda la emisión de un certificado de estudios?", modo="auto")
    assert d["citas"][0]["doc_id"] == "D09"
    d = _chat(app_remota, "¿Cuánto tarda la emisión de un certificado de estudios?")
    assert d["abstenida"] is True and d["citas"] == []
    _chat(app_remota, "hola")
    _chat(app_remota, "Envía un correo a secretaria@horizonte.example con el asunto: Prueba.")
    assert falso.peticiones == []


def test_la_clave_no_aparece_en_health_trazas_sqlite_logs_ni_errores(app_remota, falso, caplog):
    caplog.set_level(logging.DEBUG)
    client = app_remota
    h = client.get("/health")
    remoto = h.json()["proveedores"]["remoto"]
    assert remoto == {"estado": "ok", "configurado": True, "habilitado": True, "modelo": "modelo-falso",
                      "ultimo_error": None}
    textos = [h.text]
    for status in (200, 401):
        falso.status = status
        d = _chat(client, "¿Cuál es la capital de Francia?")
        textos.append(json.dumps(d))
        textos.append(client.get(f"/trace/{d['traza_id']}").text)
    textos.append(client.get("/health").text)
    textos.append(client.post("/chat", json={"mensaje": ""}).text)            # 400
    textos.append(client.post("/chat", json={"mensaje": "x", "modo": "y"}).text)  # 422
    textos.append(client.get("/trace/no-existe").text)                        # 404
    textos.append(caplog.text)
    for t in textos:
        assert CLAVE not in t and falso.url not in t
    # El User-Agent propio llega en cada petición y no lleva la clave (tarea 6.5).
    assert falso.peticiones
    for p in falso.peticiones:
        ua = {k.lower(): v for k, v in p["cabeceras"].items()}["user-agent"]
        assert ua == "ATENEA-Lumina/1.1" and CLAVE not in ua
    db = client.app.state.cfg.db_path
    for ruta in (db, Path(f"{db}-wal")):
        if ruta.exists():
            assert CLAVE.encode() not in ruta.read_bytes()
