"""Capa conversacional y modo abierto (sin llama-server: el conftest desactiva el modelo)."""
from __future__ import annotations

import pytest

from app import tools
from app.llm import Redaccion

from conftest import TEXTO_ABSTENCION

TEXTO_NO_DISPONIBLE = "No pude generar una respuesta válida ahora."  # spec modo-abierto


def _chat(client, mensaje, modo=None):
    cuerpo = {"mensaje": mensaje} if modo is None else {"mensaje": mensaje, "modo": modo}
    r = client.post("/chat", json=cuerpo)
    assert r.status_code == 200, r.text
    return r.json()


def _conversacional(d, intencion):
    assert d["intencion"] == intencion
    assert d["abstenida"] is False and d["citas"] == [] and d["sin_evidencia"] is False
    assert d["proveedor"] == "reglas" and d["modelo"] == "conversacional"
    assert d["respuesta"].strip() and "No puedo responder" not in d["respuesta"]


def test_hola_es_saludo_sin_abstencion_ni_citas(client):
    d = _chat(client, "hola")
    _conversacional(d, "saludo")
    assert "ATENEA" in d["respuesta"]


def test_saludo_no_llama_a_bm25_ni_al_modelo(client):
    orq = client.app.state.orq
    llamadas = []
    orq.indice.buscar = lambda *a, **k: llamadas.append("bm25") or []
    orq.llm.redactar = lambda *a, **k: llamadas.append("llm")
    orq.llm.conversar_libre = lambda *a, **k: llamadas.append("llm_abierto")
    d = _chat(client, "Buenos días", modo="abierto")
    assert d["intencion"] == "saludo" and llamadas == []
    t = client.get(f"/trace/{d['traza_id']}").json()
    assert t["recuperaciones"] == [] and t["inferencias"] == []
    assert any(p["nodo"] == "enrutar" and "intencion=saludo" in p["resultado"] and "modo=abierto" in p["resultado"]
               for p in t["pasos"])


def test_capacidades(client):
    d = _chat(client, "¿Qué puedes hacer?")
    _conversacional(d, "capacidades")
    assert d["respuesta"].count("\n- ") >= 3 and "cita" in d["respuesta"]


@pytest.mark.parametrize("mensaje,intencion", [
    ("gracias", "agradecimiento"), ("Muchas gracias", "agradecimiento"),
    ("adiós", "despedida"), ("hasta luego", "despedida"), ("chao", "despedida"),
    ("buenas tardes", "saludo"), ("hey", "saludo"), ("¿para qué sirves?", "capacidades"), ("ok", "conversacion"),
])
def test_intenciones_de_cortesia(client, mensaje, intencion):
    _conversacional(_chat(client, mensaje), intencion)


@pytest.mark.parametrize("mensaje", [
    "hola, ¿cuánto cuesta homologar?",
    "Hola, ¿cuántos días hábiles tengo para solicitar la homologación?",
    "ayuda con la homologación",
])
def test_saludo_con_pregunta_no_es_cortesia(mensaje):
    assert tools.intencion_conversacional(mensaje) is None


@pytest.mark.parametrize("modo", ["evidencia", "auto"])
def test_hola_con_pregunta_de_costo_va_a_documentos_y_no_inventa(client, modo):
    d = _chat(client, "hola, ¿cuánto cuesta homologar?", modo=modo)
    assert d["intencion"] == "consulta_documental"
    assert d["abstenida"] is True and d["citas"] == [] and d["respuesta"] == TEXTO_ABSTENCION
    assert d["sin_evidencia"] is False and d["desenlace"] == "abstencion"


def test_hola_con_pregunta_de_costo_en_modo_abierto_es_limite_sin_modelo(client):
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: pytest.fail("tema del Instituto: no se llama al modelo abierto")
    d = _chat(client, "hola, ¿cuánto cuesta homologar?", modo="abierto")
    assert d["abstenida"] is True and d["motivo_abstencion"] == "tema_institucional"
    assert d["proveedor"] == "reglas" and d["citas"] == [] and d["desenlace"] == "limite"


def test_hola_con_pregunta_documental_responde_con_cita(client):
    d = _chat(client, "Hola, ¿cuántos días hábiles tengo para solicitar la homologación?")
    assert d["intencion"] == "consulta_documental" and d["abstenida"] is False
    assert d["citas"][0]["doc_id"] == "D02"


def test_modo_por_defecto_es_evidencia_y_se_abstiene_fuera_del_corpus(client):
    for modo in (None, "evidencia"):
        d = _chat(client, "¿Cuál es la capital de Francia?", modo=modo)
        assert d["abstenida"] is True and d["respuesta"] == TEXTO_ABSTENCION and d["citas"] == []
        assert d["sin_evidencia"] is False and d["intencion"] == "consulta_documental"


@pytest.mark.parametrize("modo", ["abierto", "auto"])
def test_modo_abierto_sin_modelo_responde_mensaje_controlado(client, modo):
    d = _chat(client, "¿Cuál es la capital de Francia?", modo=modo)
    assert d["respuesta"] == TEXTO_NO_DISPONIBLE
    assert d["intencion"] == "abierto" and d["sin_evidencia"] is True
    assert d["citas"] == [] and d["abstenida"] is False and d["modelo"] == "no_disponible"
    assert d["desenlace"] == "no_disponible" and d["modo"] == modo


def test_modo_abierto_con_modelo_responde_sin_citas(client):
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: Redaccion("La capital de Francia es París.", "local", "falso", 5, False,
                                                  "modo_abierto")
    d = _chat(client, "¿Cuál es la capital de Francia?", modo="abierto")
    assert d["respuesta"] == "La capital de Francia es París."
    assert d["intencion"] == "abierto" and d["sin_evidencia"] is True and d["citas"] == []
    t = client.get(f"/trace/{d['traza_id']}").json()
    assert t["citas"] == [] and any(p["nodo"] == "generar_abierto" for p in t["pasos"])


def test_auto_con_evidencia_responde_con_cita(client):
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: pytest.fail("con evidencia no se usa el modo abierto")
    d = _chat(client, "¿Cuánto tarda la emisión de un certificado de estudios?", modo="auto")
    assert d["citas"][0]["doc_id"] == "D09" and d["sin_evidencia"] is False and d["desenlace"] == "rag_cita"


def test_modo_abierto_con_tema_del_instituto_es_limite_declarado(client):
    # Modo abierto = solo respuestas generales: ni documentos ni datos del Instituto.
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: pytest.fail("tema del Instituto: no se llama al modelo abierto")
    d = _chat(client, "¿Cuánto tarda la emisión de un certificado de estudios?", modo="abierto")
    assert d["abstenida"] is True and d["motivo_abstencion"] == "tema_institucional" and d["citas"] == []


def test_auto_no_responde_lo_que_el_documento_declara_ausente(client):
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: pytest.fail("capa b: no se llama al modelo abierto")
    d = _chat(client, "¿Qué documentos son obligatorios para homologar?", modo="auto")
    assert d["abstenida"] is True and d["respuesta"] == TEXTO_ABSTENCION


@pytest.mark.parametrize("pregunta", ["¿Cuál es el horario del gimnasio?", "¿Cuál es el menú de la cafetería esta semana?"])
def test_modo_abierto_no_inventa_datos_del_instituto(client, pregunta):
    # En vivo, Qwen 0.5B inventó "7:00 a 19:00" para el gimnasio: un tema que toca el corpus no va al modelo.
    orq = client.app.state.orq
    orq.llm.conversar_libre = lambda q: pytest.fail("tema del corpus: no se llama al modelo abierto")
    for modo in ("auto", "abierto"):
        d = _chat(client, pregunta, modo=modo)
        assert d["abstenida"] is True and d["sin_evidencia"] is False and d["citas"] == []
        assert d["motivo_abstencion"] in ("sin_evidencia", "dato_no_soportado", "tema_institucional")


def test_modo_invalido_es_422(client):
    r = client.post("/chat", json={"mensaje": "hola", "modo": "libre"})
    assert r.status_code == 422 and r.json()["codigo"] == "modo_invalido"
