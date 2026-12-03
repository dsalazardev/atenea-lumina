"""Señales medibles de calidad de una salida generativa del modo abierto (design.md D7).

Son heurísticas: detectan síntomas, no garantizan que una salida sea verdadera. Ni el modelo local ni el
remoto garantizan cero alucinaciones. Se aplican igual a la salida local y a la remota.
"""
from __future__ import annotations

import re

from .rag import PATRON_DOC, PATRON_MES, normalizar, tokenizar

LARGO_MAX = 700  # caracteres; mismo límite que llm.py y remote.py antes de este change
PATRON_INSTITUTO = re.compile(r"\b(instituto|horizonte)\b")
PATRON_HORA = re.compile(r"\b\d{1,2}:\d{2}\b")
SENALES = ("vacia", "truncada", "larga", "repetitiva", "referencia_documento", "dato_institucional", "no_responde")


def proporcion_trigramas(texto: str) -> float:
    """Trigramas de palabras distintos sobre el total. 1.0 si el texto tiene menos de tres trigramas."""
    palabras = re.findall(r"\w+", normalizar(texto))
    trigramas = [tuple(palabras[i:i + 3]) for i in range(len(palabras) - 2)]
    if len(trigramas) < 3:
        return 1.0
    return len(set(trigramas)) / len(trigramas)


def detectar(texto: str, pregunta: str, *, finish_reason: str | None = None, repeticion_min: float,
             titulos: tuple[str, ...] | list[str] = ()) -> str | None:
    """Devuelve la primera señal que muestra la salida, o None si no muestra ninguna."""
    limpio = (texto or "").strip()
    if not limpio:
        return "vacia"
    if finish_reason == "length":
        return "truncada"
    if len(limpio) > LARGO_MAX:
        return "larga"
    if proporcion_trigramas(limpio) < repeticion_min:
        return "repetitiva"
    norm = normalizar(limpio)
    if PATRON_DOC.search(limpio) or any(normalizar(t) in norm for t in titulos):
        return "referencia_documento"
    if PATRON_INSTITUTO.search(norm) and (re.search(r"\d", limpio) or PATRON_MES.search(norm) or PATRON_HORA.search(limpio)):
        return "dato_institucional"
    terminos = set(tokenizar(pregunta))
    if terminos and not terminos & set(tokenizar(limpio)):
        return "no_responde"
    return None
