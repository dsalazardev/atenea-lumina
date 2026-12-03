"""Entrada universal, modo auto y router local/remoto (spec entrada-universal de atenea-producto-confiable).

Remoto: servidor falso en 127.0.0.1 con una clave de prueba. Local: simulado; nunca llama a llama-server.
Datos personales: solo ficticios.
"""
from __future__ import annotations

import json

import pytest

from app import tools
from app.config import TEXTO_ABIERTO_NO_DISPONIBLE, TEXTO_ABSTENCION, TEXTO_ACLARACION, TEXTO_SIN_WEB
from test_remoto_dotenv import CLAVE
from test_router import VALIDA_LOCAL, VALIDA_REMOTA, LocalSimulado, _app, _chat, _traza, falso  # noqa: F401

FRANCIA = "¿Cuál es la capital de Francia?"


def _sin_rag_ni_modelo(c, d):
    t = _traza(c, d)
    assert t["recuperaciones"] == [] and t["inferencias"] == []
    return t


# ============================================================ cortesía tolerante, por reglas
@pytest.mark.parametrize("mensaje", ["Hola", "Holaa", "Holaaa", "Holi", "Buenas", "Buenasss", "Hey", "Buenos días",
                                     "Buenas tardes", "Buenas noches", "holaaa!!", "HOLA"])
def test_saludos_tolerantes_por_reglas_sin_rag(falso, mensaje):
    with _app(falso, "auto") as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        for modo in ("auto", "evidencia", "abierto"):
            d = _chat(c, mensaje, modo=modo)
            assert d["intencion"] == "saludo" and d["proveedor"] == "reglas" and d["abstenida"] is False
            assert d["desenlace"] == "reglas" and d["citas"] == [] and d["respuesta"] != TEXTO_ABSTENCION
            _sin_rag_ni_modelo(c, d)
    assert local.llamadas == 0 and falso.peticiones == []


@pytest.mark.parametrize("mensaje,intencion", [
    ("¿Qué puedes hacer?", "capacidades"), ("Gracias", "agradecimiento"), ("Adiós", "despedida"),
    ("¿Qué puedo preguntar?", "sugerencias"), ("¿Qué preguntas puedo hacer?", "sugerencias"),
    ("Dame ejemplos", "sugerencias"), ("No sé qué preguntar", "sugerencias"), ("¿Qué puedo preguntaaar?", "sugerencias"),
])
def test_capacidades_y_sugerencias_por_reglas(falso, mensaje, intencion):
    with _app(falso, "auto") as c:
        d = _chat(c, mensaje, modo="auto")
        assert d["intencion"] == intencion and d["proveedor"] == "reglas" and d["abstenida"] is False
        _sin_rag_ni_modelo(c, d)
    assert falso.peticiones == []


# ============================================================ frase no reconocida: nunca abstención documental
@pytest.mark.parametrize("mensaje", ["asdf", "qwerty", "jkjkjk", "???", "...", "zxcv asdf"])
def test_tecleo_al_azar_pide_aclaracion(falso, mensaje):
    with _app(falso, "auto") as c:
        for modo in ("auto", "evidencia", "abierto"):
            d = _chat(c, mensaje, modo=modo)
            assert d["intencion"] == "aclaracion" and d["respuesta"] == TEXTO_ACLARACION
            assert d["abstenida"] is False and d["motivo_abstencion"] is None and d["proveedor"] == "reglas"
            _sin_rag_ni_modelo(c, d)
    assert falso.peticiones == []


def test_capital_de_francia_en_auto_es_general_sin_evidencia(falso):
    with _app(falso, "auto") as c:
        local = LocalSimulado("La capital de Francia es París.")
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c, FRANCIA, modo="auto")
        assert d["intencion"] == "abierto" and d["sin_evidencia"] is True and d["citas"] == []
        assert d["fuentes"] == [] and d["abstenida"] is False and d["desenlace"] == "local_ok"
        assert d["proveedor"] == "local" and d["modelo"] == "qwen-falso" and d["modo"] == "auto"
        t = _traza(c, d)
        assert t["recuperaciones"] == [] and "general" in next(p["resultado"] for p in t["pasos"]
                                                               if p["nodo"] == "clasificar")
    assert local.llamadas == 1 and falso.peticiones == []  # local válido: no se llama al remoto


@pytest.mark.parametrize("mensaje", ["¿Cuánto cuesta homologar?", "hola, ¿cuánto cuesta homologar?",
                                     "Holaaa, ¿cuánto cuesta homologar?"])
def test_costo_en_auto_va_al_rag_y_se_abstiene(falso, mensaje):
    with _app(falso, "auto") as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c, mensaje, modo="auto")
        assert d["intencion"] == "consulta_documental" and d["abstenida"] is True
        assert d["respuesta"] == TEXTO_ABSTENCION and d["motivo_abstencion"] in ("sin_evidencia", "dato_no_soportado")
        assert d["citas"] == [] and d["desenlace"] == "abstencion"
        assert _traza(c, d)["recuperaciones"] != []  # sí pasó por el RAG
    assert local.llamadas == 0 and falso.peticiones == []


@pytest.mark.parametrize("mensaje", ["Búscalo en internet", "búscalo en Google", "busca en la web la respuesta"])
def test_pedir_internet_es_limite_declarado_sin_web(falso, mensaje):
    with _app(falso, "auto") as c:
        for modo in ("auto", "evidencia", "abierto"):
            d = _chat(c, mensaje, modo=modo)
            assert d["respuesta"] == TEXTO_SIN_WEB and d["motivo_abstencion"] == "sin_busqueda_web"
            assert d["proveedor"] == "reglas" and d["desenlace"] == "limite"
            _sin_rag_ni_modelo(c, d)
    assert falso.peticiones == []


@pytest.mark.parametrize("cuerpo,codigo", [({"mensaje": ""}, "mensaje_vacio"), ({"mensaje": "   "}, "mensaje_vacio"),
                                           ({"mensaje": "a" * 501}, "mensaje_largo")])
def test_vacio_o_largo_es_400(falso, cuerpo, codigo):
    with _app(falso, "auto") as c:
        r = c.post("/chat", json={**cuerpo, "modo": "auto"})
        assert r.status_code == 400 and r.json()["codigo"] == codigo


def test_ninguna_frase_corriente_termina_en_abstencion_documental_por_no_reconocerse(falso):
    with _app(falso, "auto") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(VALIDA_LOCAL)
        for m in ("Holaaa", "asdf", FRANCIA, "jajaja", "ok", "¿Qué es la fotosíntesis?"):
            d = _chat(c, m, modo="auto")
            assert d["respuesta"] != TEXTO_ABSTENCION, m
            assert tools.enrutar(m, "auto") not in ("consultar_documento",), m


# ============================================================ router en modo auto
def test_local_only_nunca_llama_al_remoto(falso):
    with _app(falso, "local_only") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado("")
        d = _chat(c, FRANCIA, modo="auto")
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE and d["proveedor"] == "local"
    assert falso.peticiones == []


def test_auto_local_rechazado_llama_a_deepseek(falso):
    falso.texto = "La capital de Italia es Roma."
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        local = LocalSimulado("Hola, ¿en qué puedo ayudarte hoy?")  # no responde a la pregunta
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c, FRANCIA.replace("Francia", "Italia"), modo="auto")
        assert d["proveedor"] == "remoto" and d["respuesta"] == falso.texto and d["desenlace"] == "remoto_ok"
        assert d["fallback"] is True and d["sin_evidencia"] is True
        t = _traza(c, d)
        assert [i["proveedor"] for i in t["inferencias"]] == ["local", "remoto"]
        assert t["inferencias"][0]["motivo"].startswith("local_rechazado:")
    assert local.llamadas == 1 and len(falso.peticiones) == 1


def test_local_rechazado_sin_remoto_informa_el_modelo_local_no_no_disponible(falso):
    # Caso de la traza 2853cd29…: el local respondió y se rechazó; no es «modelo=no_disponible».
    with _app(falso, "local_only") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado("Hola, ¿en qué puedo ayudarte hoy?")
        d = _chat(c, FRANCIA, modo="auto")
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE
        assert d["proveedor"] == "local" and d["modelo"] == "qwen-falso"
        assert d["motivo_proveedor"] == "local_rechazado:no_responde" and d["desenlace"] == "local_rechazado"
        pasos = {p["nodo"]: p["resultado"] for p in _traza(c, d)["pasos"]}
        assert "local_rechazado" in pasos["desenlace"]
    assert falso.peticiones == []


def test_local_no_disponible_si_informa_no_disponible(falso):
    with _app(falso, "local_only") as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado(None)
        d = _chat(c, FRANCIA, modo="auto")
        assert d["modelo"] == "no_disponible" and d["desenlace"] == "no_disponible"


def test_auto_deepseek_falla_sin_local_valido_mensaje_controlado(falso):
    falso.status = 500
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        local = LocalSimulado("")
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c, FRANCIA, modo="auto")
        assert d["respuesta"] == TEXTO_ABIERTO_NO_DISPONIBLE
        assert d["proveedor"] == "remoto" and d["modelo"] == "modelo-falso" and d["motivo_proveedor"] == "remoto_error"
        assert [i["proveedor"] for i in _traza(c, d)["inferencias"]] == ["local", "remoto"]  # nunca local tras remoto
    assert local.llamadas == 1


def test_remote_only_nunca_llama_al_local(falso):
    falso.texto = "La capital de Francia es París."
    with _app(falso, "remote_only") as c:
        local = LocalSimulado(VALIDA_LOCAL)
        c.app.state.orq.llm.conversar_libre = local
        d = _chat(c, FRANCIA, modo="auto")
        assert d["proveedor"] == "remoto" and d["desenlace"] == "remoto_ok"
    assert local.llamadas == 0


def test_evidencia_nunca_usa_el_remoto_ni_responde_en_general(falso):
    with _app(falso, "remote_only") as c:
        d = _chat(c, FRANCIA, modo="evidencia")
        assert d["abstenida"] is True and d["respuesta"] == TEXTO_ABSTENCION and d["proveedor"] != "remoto"
    assert falso.peticiones == []


def test_cuerpo_remoto_sin_datos_personales_ni_documentos(falso):
    with _app(falso, "remote_only") as c:
        d = _chat(c, "Me llamo Ana Pruebas Ficticia, mi teléfono es 3009998877 y mi documento es 99887766. "
                     "¿Qué es la fotosíntesis?", modo="auto")
        assert d["proveedor"] == "remoto"
    texto = json.dumps(falso.peticiones[0]["cuerpo"], ensure_ascii=False)
    for dato in ("Ana Pruebas", "3009998877", "99887766"):
        assert dato not in texto
    assert not any(f"D{i:02d}" in texto for i in range(1, 13))
    assert [m["role"] for m in falso.peticiones[0]["cuerpo"]["messages"]] == ["system", "user"]


def test_la_clave_no_sale_en_respuesta_traza_ni_health(falso):
    falso.status = 401
    with _app(falso, "auto", local_presupuesto_tokens=100000) as c:
        c.app.state.orq.llm.conversar_libre = LocalSimulado("")
        d = _chat(c, FRANCIA, modo="auto")
        expuesto = json.dumps(d) + json.dumps(_traza(c, d)) + c.get("/health").text + c.get("/").text
        assert CLAVE not in expuesto
        assert d["motivo_proveedor"] == "remoto_auth"
