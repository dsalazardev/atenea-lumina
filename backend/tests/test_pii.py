"""Enmascaramiento de datos personales (tarea 6.1; design.md D9). Todos los datos son ficticios.

Es de mejor esfuerzo: no promete anonimato. Se comprueba que el cuerpo remoto, /trace y los bytes de SQLite
no contienen el dato original.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Config, Secreto
from app.db import redactar_pii
from app.main import create_app
from test_remoto_dotenv import CLAVE, Falso

# Sin correo: con la palabra «correo» o una dirección de correo, tools.enrutar (escenario 2) lleva el mensaje a
# redactar_correo con aprobación y nunca al remoto. El marcador [correo] se prueba en test_pii_marcadores.
PREGUNTA = ("Soy Ana Prueba, cédula 1012345678, vivo en Calle 10 # 20-30 y "
            "mi número es 300 555 0199; ¿qué es la fotosíntesis?")
ORIGINALES = ("300 555 0199", "1012345678", "Calle 10 # 20-30", "Ana Prueba")


@pytest.mark.parametrize("texto,esperado", [
    ("mi correo es ana@ejemplo.test", "mi correo es [correo]"),
    ("llámame al 300 555 0199", "llámame al [telefono]"),
    ("cédula 1012345678", "[documento]"),
    ("CC 12.345.678", "[documento]"),
    ("pasaporte AB no. 123456", "[documento]"),
    ("vivo en Calle 10 # 20-30", "vivo en [direccion]"),
    ("Cra 7 No. 45-12 piso 3", "[direccion] piso 3"),
    ("me llamo Luis Ejemplo", "me llamo [nombre]"),
    ("De parte de María José del Valle.", "De parte de [nombre]."),
    ("mi nombre es Pedro", "mi nombre es [nombre]"),
])
def test_pii_marcadores(texto, esperado):
    assert redactar_pii(texto) == esperado


@pytest.mark.parametrize("texto", [
    "soy estudiante de primer semestre",            # sin mayúscula: no es un nombre detectable
    "La inscripción es del 12 al 23 de enero de 2026.",
    "El certificado se emite en cinco días hábiles.",
])
def test_pii_no_altera_texto_sin_datos_personales(texto):
    assert redactar_pii(texto) == texto


def test_pii_nombre_no_detectado_es_mejor_esfuerzo():
    # Sin «me llamo», «soy», «mi nombre es» ni «de parte de», el nombre pasa: no se promete anonimato.
    assert redactar_pii("Laura Ficticia pregunta por la fotosíntesis") == "Laura Ficticia pregunta por la fotosíntesis"


def test_pii_cuerpo_remoto_traza_y_sqlite_sin_datos_originales(tmp_path):
    falso = Falso()
    falso.texto = "La fotosíntesis convierte la luz en energía química."
    try:
        cfg = Config(router_mode="remote_only", remote_enabled=True, remote_base_url=falso.url,
                     remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False,
                     db_path=tmp_path / "pii.db")
        with TestClient(create_app(cfg=cfg)) as c:
            d = c.post("/chat", json={"mensaje": PREGUNTA, "modo": "abierto"}).json()
            assert d["proveedor"] == "remoto"
            traza = c.get(f"/trace/{d['traza_id']}").text
        cuerpo = json.dumps(falso.peticiones[0]["cuerpo"], ensure_ascii=False)
        for marcador in ("[telefono]", "[documento]", "[direccion]", "[nombre]"):
            assert marcador in cuerpo, marcador
        for dato in ORIGINALES:
            assert dato not in cuerpo and dato not in traza, dato
        for ruta in (cfg.db_path, Path(f"{cfg.db_path}-wal")):
            if ruta.exists():
                datos = ruta.read_bytes()
                for dato in ORIGINALES:
                    assert dato.encode("utf-8") not in datos, (ruta.name, dato)
    finally:
        falso.cerrar()


def test_pii_con_correo_va_a_la_accion_con_aprobacion_y_no_al_remoto():
    falso = Falso()
    try:
        cfg = Config(router_mode="remote_only", remote_enabled=True, remote_base_url=falso.url,
                     remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False)
        with TestClient(create_app(cfg=cfg)) as c:
            d = c.post("/chat", json={"mensaje": "Contacto: ana@ejemplo.test; ¿qué es París?", "modo": "abierto"}).json()
        assert d["accion_propuesta"]["herramienta"] == "redactar_correo" and falso.peticiones == []
    finally:
        falso.cerrar()


def test_pii_no_bloquea_el_remoto():
    falso = Falso()
    try:
        cfg = Config(router_mode="remote_only", remote_enabled=True, remote_base_url=falso.url,
                     remote_model="modelo-falso", remote_api_key=Secreto(CLAVE), llm_enabled=False)
        with TestClient(create_app(cfg=cfg)) as c:
            c.post("/chat", json={"mensaje": "Mi número es 300 555 0199; ¿qué es París?", "modo": "abierto"})
        assert len(falso.peticiones) == 1
    finally:
        falso.cerrar()
