"""Router de modelos del modo abierto (tareas 5.1, 6.3 y 6.4 de atenea-producto-confiable; design.md D6 y D8).

Remoto: servidor falso en 127.0.0.1 con una clave de prueba. Local: simulado con Redaccion; nunca llama.
"""
from __future__ import annotations

import json
import os

import pytest
from fastapi.testclient import TestClient

from app.config import TEXTO_ABIERTO_NO_DISPONIBLE, TEXTO_ABSTENCION, Config, Secreto
from app.llm import Redaccion
from app.main import create_app
from test_remoto_dotenv import CLAVE, Falso

FOTO = "¿Qué es la fotosíntesis?"
VALIDA_LOCAL = "La fotosíntesis convierte luz en energía química en las plantas."
VALIDA_REMOTA = "La fotosíntesis es el proceso con el que las plantas convierten luz en energía química."


@pytest.fixture()
def falso():
    f = Falso()
    f.texto = VALIDA_REMOTA
    yield f
    f.cerrar()


def _app(falso: Falso | None, router: str, **kw) -> TestClient:
    base = dict(router_mode=router, remote_enabled=True, remote_base_url=falso.url if falso else "",
                remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False, remote_timeout_s=0.5)
    base.update(kw)
    return TestClient(create_app(cfg=Config(**base)))


class LocalSimulado:
    """Sustituye conversar_libre y cuenta las llamadas."""

    def __init__(self, texto: str | None, finish_reason: str | None = "stop"):
        self.texto, self.finish_reason, self.llamadas = texto, finish_reason, 0

    def __call__(self, pregunta: str) -> Redaccion:
        self.llamadas += 1
        if self.texto is None:  # local no disponible
            return Redaccion("", "local", "no_disponible", 0, True, "llm_no_disponible")
        return Redaccion(self.texto, "local", "qwen-falso", 5, False, "modo_abierto", finish_reason=self.finish_reason)


def _chat(c, mensaje=FOTO, modo="abierto"):
    r = c.post("/chat", json={"mensaje": mensaje, "modo": modo})
    assert r.status_code == 200, r.text
    return r.json()


def _traza(c, d):
    return c.get(f"/trace/{d['traza_id']}").json()


def _paso(t, nodo):
    return next(p["resultado"] for p in t["pasos"] if p["nodo"] == nodo)


# ============================================================ 5.1 router local_only y modo evidencia
def test_router_modo_por_defecto_es_local_only(monkeypatch):
    for v in ("ATENEA_ROUTER_MODE", "ATENEA_REMOTE_ENABLED"):
        monkeypatch.delenv(v, raising=False)
    cfg = Config()
    assert cfg.router_mode == "local_only" and cfg.remote_enabled is False
    with TestClient(create_app(cfg=Config(llm_enabled=False))) as c:
        h = c.get("/health").json()
        assert h["router"] == "local_only" and h["proveedores"]["remoto"]["habilitado"] is False
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["proveedor"] == "local" and d["respuesta"] == VALIDA_LOCAL
        assert "modo_router=local_only" in _paso(_traza(c, d), "router")


def test_router_local_only_con_remoto_habilitado_no_llama_al_remoto(falso):
    with _app(falso, "local_only") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        d = _chat(c)
        assert d["proveedor"] == "local"
        assert c.get("/health").json()["proveedores"]["remoto"]["estado"] == "deshabilitado"
    assert falso.peticiones == []


@pytest.mark.parametrize("router", ["auto", "remote_only"])
def test_router_modo_evidencia_nunca_usa_el_remoto(falso, router):
    with _app(falso, router) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        for pregunta in ("¿Cuánto tarda la emisión de un certificado de estudios?",
                         "¿Cuál es el menú de la cafetería esta semana?", "¿Cuál es la capital de Francia?"):
            d = _chat(c, pregunta, modo="evidencia")
            assert d["proveedor"] != "remoto"
            t = _traza(c, d)
            assert all(p["nodo"] != "router" for p in t["pasos"])
            assert all(i["proveedor"] != "remoto" for i in t["inferencias"])
    assert falso.peticiones == []


def test_router_paso_de_traza_registra_la_decision(falso):
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        p = _paso(_traza(c, _chat(c)), "router")
        for campo in ("modo_router=auto", "orden=local>remoto", "motivo=presupuesto_local", "tokens_estimados=",
                      "metodo_estimacion=caracteres", "estimado=true", "presupuesto=100000"):
            assert campo in p, campo


# ============================================================ 6.3 auto: filas de la tabla D8
def test_auto_dentro_del_presupuesto_local_valido(falso):
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["proveedor"] == "local" and d["respuesta"] == VALIDA_LOCAL and d["sin_evidencia"] is True
        t = _traza(c, d)
        assert [(i["proveedor"], i["motivo"]) for i in t["inferencias"]] == [("local", "presupuesto_local")]
    assert falso.peticiones == [] and local.llamadas == 1


@pytest.mark.parametrize("texto,finish,senal", [
    ("", "stop", "vacia"),
    (VALIDA_LOCAL, "length", "truncada"),
    ("El Instituto Universitario Horizonte abre de 7:00 a 19:00.", "stop", "dato_institucional"),
    (None, None, None),  # local no disponible
])
def test_auto_dentro_del_presupuesto_local_rechazado_va_al_remoto(falso, texto, finish, senal):
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(texto, finish)
        d = _chat(c)
        assert d["proveedor"] == "remoto" and d["respuesta"] == VALIDA_REMOTA
        t = _traza(c, d)
        assert [i["proveedor"] for i in t["inferencias"]] == ["local", "remoto"]
        if senal:
            assert t["inferencias"][0]["motivo"] == f"local_rechazado:{senal}"
        assert t["inferencias"][1]["motivo"] == "remoto_tras_rechazo"
    assert len(falso.peticiones) == 1


@pytest.mark.parametrize("status,texto", [(500, VALIDA_REMOTA), (200, "Según [D03], el plazo es de 30 días.")])
def test_auto_dentro_del_presupuesto_local_y_remoto_fallan(falso, status, texto):
    falso.status, falso.texto = status, texto
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        local = LocalSimulado("")
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        # Se informa el último intento tal como fue: el remoto respondió (mal) o falló; no «no_disponible».
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE and d["modelo"] == "modelo-falso"
        assert d["proveedor"] == "remoto" and d["fallback"] is True
        assert d["desenlace"] == ("remoto_error" if status == 500 else "remoto_rechazado")
        t = _traza(c, d)
        assert [i["proveedor"] for i in t["inferencias"]] == ["local", "remoto"]  # nunca local tras remoto
        assert local.llamadas == 1
        if status == 500:
            assert t["inferencias"][1]["error_codigo"] == "remoto_error"
        else:
            assert t["inferencias"][1]["motivo"] == "remoto_rechazado:referencia_documento"


def test_auto_presupuesto_excedido_remoto_valido_sin_llamar_al_local(falso):
    with _app(falso, "auto", local_presupuesto_tokens=10) as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["proveedor"] == "remoto" and d["respuesta"] == VALIDA_REMOTA
        t = _traza(c, d)
        assert "motivo=presupuesto_excedido" in _paso(t, "router") and "presupuesto=10" in _paso(t, "router")
        assert [(i["proveedor"], i["motivo"]) for i in t["inferencias"]] == [("remoto", "presupuesto_excedido")]
    assert local.llamadas == 0


@pytest.mark.parametrize("status,texto", [(500, VALIDA_REMOTA), (200, "Según [D03], el plazo es de 30 días.")])
def test_auto_presupuesto_excedido_remoto_falla_no_vuelve_al_local(falso, status, texto):
    falso.status, falso.texto = status, texto
    with _app(falso, "auto", local_presupuesto_tokens=10) as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE and d["modelo"] == "modelo-falso"
        assert d["motivo_proveedor"] == ("remoto_error" if status == 500 else "remoto_rechazado:referencia_documento")
        assert [i["proveedor"] for i in _traza(c, d)["inferencias"]] == ["remoto"]
    assert local.llamadas == 0


def test_auto_presupuesto_excedido_sin_remoto_usa_el_local(falso):
    with _app(falso, "auto", local_presupuesto_tokens=10, remote_enabled=False) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        d = _chat(c)
        assert d["proveedor"] == "local" and d["respuesta"] == VALIDA_LOCAL
        t = _traza(c, d)
        assert "motivo=presupuesto_excedido_sin_remoto" in _paso(t, "router")
        assert [(i["proveedor"], i["motivo"]) for i in t["inferencias"]] == [
            ("local", "presupuesto_excedido_sin_remoto")]
    assert falso.peticiones == []


def test_auto_sin_presupuesto_local_primero(falso):
    with _app(falso, "auto") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        d = _chat(c)
        assert d["proveedor"] == "local"
        t = _traza(c, d)
        assert "presupuesto=no_configurado" in _paso(t, "router")
        assert t["inferencias"][0]["motivo"] == "presupuesto_no_configurado"
    assert falso.peticiones == []


def test_auto_remoto_deshabilitado_y_local_vacio_mensaje_controlado(falso):
    with _app(falso, "auto", remote_enabled=False) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado("")
        d = _chat(c)
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE
    assert falso.peticiones == []


# ============================================================ 6.4 remote_only sin local
def test_remote_only_responde_con_el_remoto_y_cuerpo_de_dos_mensajes(falso):
    with _app(falso, "remote_only") as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["proveedor"] == "remoto" and d["modelo"] == "modelo-falso"
        assert d["sin_evidencia"] is True and d["citas"] == []
    cuerpo = falso.peticiones[0]["cuerpo"]
    assert [m["role"] for m in cuerpo["messages"]] == ["system", "user"]
    texto = json.dumps(cuerpo, ensure_ascii=False)
    assert not any(f"D{i:02d}" in texto for i in range(1, 13)) and "FRASE" not in texto
    assert local.llamadas == 0


@pytest.mark.parametrize("caso", ["sin_clave", "salida_rechazada"])
def test_remote_only_sin_salida_valida_mensaje_controlado_sin_local(falso, caso):
    kw = {"remote_api_key": Secreto("")} if caso == "sin_clave" else {}
    if caso == "salida_rechazada":
        falso.texto = "El Instituto Universitario Horizonte abre de 7:00 a 19:00."
    with _app(falso, "remote_only", **kw) as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c)
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE and d["proveedor"] == "remoto"
        # Sin clave el remoto no estaba disponible; con salida rechazada sí respondió y conserva su modelo.
        assert d["modelo"] == ("no_disponible" if caso == "sin_clave" else "modelo-falso")
        t = _traza(c, d)
        assert all(i["proveedor"] != "local" for i in t["inferencias"])
        if caso == "salida_rechazada":
            assert t["inferencias"][0]["motivo"] == "remoto_rechazado:dato_institucional"
            assert c.get("/health").json()["proveedores"]["remoto"]["estado"] == "error"
    assert local.llamadas == 0
    assert len(falso.peticiones) == (0 if caso == "sin_clave" else 1)


def test_remote_only_tema_del_instituto_se_abstiene_sin_peticion(falso):
    with _app(falso, "remote_only") as c:
        d = _chat(c, "¿Cuál es el horario del gimnasio?")
        assert d["abstenida"] is True and d["motivo_abstencion"] == "tema_institucional"
        assert _traza(c, d)["inferencias"] == []
    assert falso.peticiones == []


def test_remote_only_sin_memoria_entre_turnos(falso):
    with _app(falso, "remote_only") as c:
        _chat(c, "¿Qué es la Torre Eiffel de París?")
        _chat(c, "¿y cuántos habitantes tiene?")
    segunda = falso.peticiones[1]["cuerpo"]["messages"]
    assert len(segunda) == 2 and "Eiffel" not in json.dumps(segunda, ensure_ascii=False)


def test_mensaje_controlado_es_neutral():
    assert TEXTO_ABIERTO_NO_DISPONIBLE == "No pude generar una respuesta válida ahora."
    assert "local" not in TEXTO_ABIERTO_NO_DISPONIBLE and "remoto" not in TEXTO_ABIERTO_NO_DISPONIBLE


def test_router_no_lee_la_variable_real_de_presupuesto(monkeypatch):
    monkeypatch.setenv("ATENEA_LOCAL_PRESUPUESTO_TOKENS", "1229")
    assert Config().local_presupuesto_tokens == 1229
    monkeypatch.delenv("ATENEA_LOCAL_PRESUPUESTO_TOKENS")
    assert Config().local_presupuesto_tokens is None
    assert os.environ.get("ATENEA_REMOTE_API_KEY") is None  # los tests nunca ven la clave real
