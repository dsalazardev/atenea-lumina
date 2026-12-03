"""Señales de calidad del modo abierto (tarea 6.2; design.md D7). Una prueba por señal.

El umbral de repetición viene de docs/evidencias/senales_local_2026-12-03.json (0,6).
"""
from __future__ import annotations

import pytest

from app.config import Config
from app.senales import LARGO_MAX, SENALES, detectar, proporcion_trigramas

P = "¿Qué es la fotosíntesis?"
BUENA = "La fotosíntesis convierte luz en energía química en las plantas."
UMBRAL = Config().senal_repeticion_min


def _d(texto, pregunta=P, fin="stop", titulos=()):
    return detectar(texto, pregunta, finish_reason=fin, repeticion_min=UMBRAL, titulos=titulos)


def test_senal_umbral_de_repeticion_es_el_medido():
    assert UMBRAL == 0.6


def test_senal_salida_valida_no_muestra_ninguna():
    assert _d(BUENA) is None


def test_senal_vacia():
    assert _d("") == "vacia" and _d("   \n ") == "vacia"


def test_senal_truncada_por_finish_reason():
    assert _d(BUENA, fin="length") == "truncada"
    assert _d(BUENA, fin=None) is None  # sin finish_reason no se marca


def test_senal_larga():
    assert _d("La fotosíntesis " + "a" * LARGO_MAX) == "larga"


def test_senal_repetitiva():
    # Salida real registrada (0,4595) en senales_local_2026-12-03.json.
    texto = ("1. El sol sale por el este y se pone por el oeste.\n2. El sol sale por el este y se pone por el oeste.\n"
             "3. El sol sale por el este y se pone por el oeste.")
    assert proporcion_trigramas(texto) < UMBRAL
    assert _d(texto, pregunta="¿Por dónde sale el sol?") == "repetitiva"


def test_senal_referencia_documento_por_codigo_y_por_titulo():
    assert _d("Según [D03], la fotosíntesis es un proceso.") == "referencia_documento"
    assert _d("La fotosíntesis aparece en el Reglamento de biblioteca.",
              titulos=("Reglamento de biblioteca",)) == "referencia_documento"


def test_senal_dato_institucional():
    assert _d("El Instituto Universitario Horizonte abre de 7:00 a 19:00.",
              pregunta="¿A qué hora abre el gimnasio?") == "dato_institucional"
    assert _d("El Instituto cierra en diciembre.", pregunta="¿Cuándo cierra el gimnasio?") == "dato_institucional"


def test_senal_no_responde():
    assert _d("Me gusta el color azul del cielo.") == "no_responde"


def test_senal_lista_completa():
    assert SENALES == ("vacia", "truncada", "larga", "repetitiva", "referencia_documento", "dato_institucional",
                       "no_responde")


@pytest.mark.parametrize("texto", ["Hola.", "Sí, es correcto."])
def test_senal_texto_corto_no_es_repetitivo(texto):
    assert proporcion_trigramas(texto) == 1.0
