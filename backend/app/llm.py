"""Proveedor de redacción: llama.cpp local (OpenAI-compatible) con respaldo extractivo.

Regla del slice: la cita y la abstención las decide el programa. El modelo solo puede
reescribir la frase extractiva; si introduce cifras nuevas, citas o texto vacío, su
salida se descarta y se usa la frase extractiva (modelo="extractivo").
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from .config import Config
from .rag import numeros

MODELO_EXTRACTIVO = "extractivo"
PATRON_CITA_MODELO = re.compile(r"\[?\bD\d{2}\b\]?")

SISTEMA = (
    "Eres ATENEA, asistente académico. Reescribe la FRASE en una sola oración clara en español, "
    "respondiendo a la PREGUNTA. Usa solo datos de la FRASE. No agregues números, fechas, "
    "documentos ni citas. No inventes nada."
)

# Modo abierto: respuesta general, sin documentos. Se le prohíbe inventar datos del Instituto.
SISTEMA_ABIERTO = (
    "Eres ATENEA, asistente de orientación académica. Responde en español, en dos o tres oraciones, "
    "de forma general y prudente. No cites documentos. Si la pregunta trata de plazos, costos, requisitos "
    "o normas del Instituto Universitario Horizonte, di que no tienes ese dato y sugiere consultar a la "
    "secretaría académica. Si no sabes la respuesta, dilo. No inventes cifras ni nombres."
)
MODELO_NO_DISPONIBLE = "no_disponible"


@dataclass
class Redaccion:
    texto: str
    proveedor: str
    modelo: str
    latencia_ms: int
    fallback: bool
    motivo: str
    error_codigo: str | None = None
    finish_reason: str | None = None  # "stop" o "length" si el proveedor lo envía (llama-server sí lo envía)


class ProveedorLocal:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._ultimo_chequeo = 0.0
        self._disponible = False
        self._latencia_health_ms: int | None = None

    @property
    def url_health(self) -> str:
        base = self.cfg.local_base_url.rstrip("/")
        return (base[:-3] if base.endswith("/v1") else base) + "/health"

    def health(self, forzar: bool = False) -> dict:
        if not self.cfg.llm_enabled:
            self._disponible = False
            return {"estado": "deshabilitado", "modelo": MODELO_EXTRACTIVO, "latencia_ms": None}
        if forzar or time.monotonic() - self._ultimo_chequeo > 10:
            t0 = time.perf_counter()
            try:
                with urllib.request.urlopen(self.url_health, timeout=self.cfg.health_timeout_s) as r:
                    self._disponible = r.status == 200
            except (urllib.error.URLError, OSError, ValueError):
                self._disponible = False
            self._latencia_health_ms = int((time.perf_counter() - t0) * 1000)
            self._ultimo_chequeo = time.monotonic()
        if self._disponible:
            return {"estado": "ok", "modelo": self.cfg.local_model, "latencia_ms": self._latencia_health_ms}
        return {"estado": "no_disponible", "modelo": MODELO_EXTRACTIVO, "latencia_ms": self._latencia_health_ms}

    def _completar(self, pregunta: str, frase: str) -> str:
        return self._chat_completions(SISTEMA, f"PREGUNTA: {pregunta}\nFRASE: {frase}")

    def _chat_completions(self, sistema: str, usuario: str) -> str:
        return self._chat_completions_detalle(sistema, usuario)[0]

    def _chat_completions_detalle(self, sistema: str, usuario: str) -> tuple[str, str | None]:
        cuerpo = json.dumps({
            "model": self.cfg.local_model,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": usuario},
            ],
            "max_tokens": self.cfg.llm_max_tokens,
            "temperature": 0,
            "cache_prompt": False,
        }).encode("utf-8")
        req = urllib.request.Request(
            self.cfg.local_base_url.rstrip("/") + "/chat/completions", data=cuerpo,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.cfg.local_timeout_s) as r:
            datos = json.loads(r.read().decode("utf-8"))
        eleccion = datos["choices"][0]
        return eleccion["message"]["content"], eleccion.get("finish_reason")

    def tokenizar(self, texto: str) -> int | None:
        """Tokens del texto según POST /tokenize de llama-server; None si no está disponible.

        /tokenize existe en llama-server b12774 (docs/evidencias/presupuesto_local_2026-12-03.json).
        """
        if self.health()["estado"] != "ok":
            return None
        base = self.cfg.local_base_url.rstrip("/")
        base = base[:-3] if base.endswith("/v1") else base
        req = urllib.request.Request(base + "/tokenize", data=json.dumps({"content": texto}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.cfg.health_timeout_s) as r:
                return len(json.loads(r.read().decode("utf-8"))["tokens"])
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
            return None

    def redactar(self, pregunta: str, frase: str) -> Redaccion:
        estado = self.health()
        if estado["estado"] != "ok":
            return Redaccion(frase, "local", MODELO_EXTRACTIVO, 0, True, f"llm_{estado['estado']}")
        t0 = time.perf_counter()
        try:
            salida = self._completar(pregunta, frase)
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as e:
            ms = int((time.perf_counter() - t0) * 1000)
            self._disponible = False
            codigo = "timeout_local" if "timed out" in str(e).lower() else "error_local"
            return Redaccion(frase, "local", MODELO_EXTRACTIVO, ms, True, "respaldo_extractivo", codigo)
        ms = int((time.perf_counter() - t0) * 1000)
        valida, razon = validar_salida(salida, frase)
        if not valida:
            return Redaccion(frase, "local", MODELO_EXTRACTIVO, ms, True, f"salida_descartada:{razon}")
        return Redaccion(salida.strip(), "local", self.cfg.local_model, ms, False, "regla_local")

    def conversar_libre(self, pregunta: str) -> Redaccion:
        """Modo abierto: el modelo local responde sin fragmento ni cita.

        Devuelve la salida tal como llega (con finish_reason); la valida el router con las señales de
        app/senales.py. Si el modelo no está o falla, texto vacío y modelo="no_disponible": no hay respaldo
        extractivo (sin fragmento no hay frase) y no se inventa una respuesta.
        """
        estado = self.health()
        if estado["estado"] != "ok":
            return Redaccion("", "local", MODELO_NO_DISPONIBLE, 0, True, f"llm_{estado['estado']}")
        t0 = time.perf_counter()
        try:
            salida, fin = self._chat_completions_detalle(SISTEMA_ABIERTO, pregunta)
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as e:
            ms = int((time.perf_counter() - t0) * 1000)
            self._disponible = False
            codigo = "timeout_local" if "timed out" in str(e).lower() else "error_local"
            return Redaccion("", "local", MODELO_NO_DISPONIBLE, ms, True, "modo_abierto_error", codigo)
        ms = int((time.perf_counter() - t0) * 1000)
        texto = re.sub(r"[ \t]{2,}", " ", salida or "").strip()
        return Redaccion(texto, "local", self.cfg.local_model, ms, False, "modo_abierto", finish_reason=fin)


def validar_salida(salida: str, frase: str) -> tuple[bool, str]:
    """La redacción del modelo es aceptable solo si no inventa cifras ni citas y conserva las de la frase."""
    texto = (salida or "").strip()
    if not texto:
        return False, "vacia"
    if len(texto) > 400:
        return False, "larga"
    if PATRON_CITA_MODELO.search(texto):
        return False, "cita_del_modelo"
    cifras_salida, cifras_frase = numeros(texto), numeros(frase)
    if not cifras_salida <= cifras_frase:
        return False, "cifra_no_soportada"
    if cifras_frase and not cifras_frase <= cifras_salida:
        return False, "cifra_omitida"
    return True, "ok"
