"""Proveedor remoto OpenCode Go (OpenAI-compatible), solo para el modo abierto.

Contrato verificado en docs/VERIFICACION_PROVEEDOR.md: POST {BASE_URL}/chat/completions con
Authorization: Bearer <clave> y la cabecera x-opencode-session (sin ella, 400 MissingSessionID).

Reglas de este módulo:
- Se usa solo si ATENEA_REMOTE_ENABLED=true, ATENEA_ROUTER_MODE no es local_only y hay clave, URL y modelo.
- Recibe solo la pregunta del usuario, con los datos personales enmascarados (correo, teléfono, documento,
  dirección y nombres detectables, db.redactar_pii; mejor esfuerzo, no anonimato), y un prompt de sistema
  general: nunca documentos, fragmentos, citas ni correos redactados.
- La salida no se filtra aquí: el router la valida con las señales de app/senales.py.
- Un único intento por consulta. Un 401/403 bloquea el remoto hasta reiniciar: no se reintenta con la misma clave.
- La clave y el identificador de sesión no se imprimen, no se registran y no se devuelven. Los errores se
  reducen a un código (remoto_auth, remoto_limite, remoto_error, remoto_timeout); nunca se guarda el texto
  de la excepción ni el cuerpo de la respuesta del proveedor.
"""
from __future__ import annotations

import json
import re
import socket
import time
import urllib.error
import urllib.request
import uuid

from .config import Config
from .db import redactar_pii
from .llm import MODELO_NO_DISPONIBLE, SISTEMA_ABIERTO, Redaccion

PROVEEDOR = "remoto"


class FalloRemoto(Exception):
    """Error del remoto reducido a un código. No lleva el mensaje original."""

    def __init__(self, codigo: str):
        super().__init__(codigo)
        self.codigo = codigo


def codigo_http(status: int) -> str:
    if status in (401, 403):
        return "remoto_auth"
    if status == 429:
        return "remoto_limite"
    return "remoto_error"  # 5xx y cualquier otro estado inesperado


class ProveedorRemoto:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        # Sesión por proceso si no se configuró una. No se muestra en /health ni en trazas.
        self._sesion = cfg.remote_session or f"atenea-{uuid.uuid4().hex}"
        self._bloqueado = False          # tras remoto_auth: no se vuelve a usar la misma clave
        self._ultimo_error: str | None = None

    # --- estado -------------------------------------------------------------------------------------------
    @property
    def habilitado(self) -> bool:
        return self.cfg.remote_enabled and self.cfg.router_mode != "local_only"

    @property
    def configurado(self) -> bool:
        return self.cfg.remoto_configurado

    def disponible(self) -> bool:
        return self.habilitado and self.configurado and not self._bloqueado

    def estado(self) -> dict:
        """Resumen para /health: nunca incluye la clave, la URL ni la sesión."""
        if not self.habilitado:
            estado = "deshabilitado"
        elif not self.configurado:
            estado = "no_configurado"
        elif self._bloqueado or self._ultimo_error:
            estado = "error"
        else:
            estado = "ok"
        return {
            "estado": estado,
            "configurado": self.configurado,
            "habilitado": self.habilitado,
            "modelo": self.cfg.remote_model or None,
            "ultimo_error": self._ultimo_error,
        }

    # --- llamada ------------------------------------------------------------------------------------------
    def _enviar(self, cuerpo: bytes) -> bytes:
        """Un POST a /chat/completions. Lanza FalloRemoto con un código; nunca con el texto original."""
        req = urllib.request.Request(
            self.cfg.remote_base_url.rstrip("/") + "/chat/completions",
            data=cuerpo,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.cfg.remote_api_key.revelar(),
                "x-opencode-session": self._sesion,
                "User-Agent": self.cfg.remote_user_agent,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.cfg.remote_timeout_s) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            status = e.code
            e.close()
            raise FalloRemoto(codigo_http(status)) from None
        except urllib.error.URLError as e:
            es_timeout = isinstance(e.reason, (TimeoutError, socket.timeout))
            raise FalloRemoto("remoto_timeout" if es_timeout else "remoto_error") from None
        except (TimeoutError, socket.timeout):
            raise FalloRemoto("remoto_timeout") from None
        except (OSError, ValueError):
            raise FalloRemoto("remoto_error") from None

    def conversar(self, pregunta: str) -> Redaccion:
        """Modo abierto por el remoto. Si no está disponible o falla, texto vacío y un código de error."""
        if not self.disponible():
            motivo = "remoto_bloqueado" if self._bloqueado else f"remoto_{self.estado()['estado']}"
            return Redaccion("", PROVEEDOR, MODELO_NO_DISPONIBLE, 0, True, motivo)
        cuerpo = json.dumps({
            "model": self.cfg.remote_model,
            "messages": [
                {"role": "system", "content": SISTEMA_ABIERTO},
                {"role": "user", "content": redactar_pii(pregunta)},
            ],
            "max_tokens": self.cfg.remote_max_tokens,
            "temperature": 0,
        }).encode("utf-8")
        t0 = time.perf_counter()
        try:
            datos = json.loads(self._enviar(cuerpo).decode("utf-8"))
            eleccion = datos["choices"][0]
            salida, fin = eleccion["message"]["content"], eleccion.get("finish_reason")
        except FalloRemoto as f:
            return self._fallo(f.codigo, t0)
        except (ValueError, KeyError, IndexError, TypeError):
            return self._fallo("remoto_error", t0)
        ms = int((time.perf_counter() - t0) * 1000)
        texto = re.sub(r"[ \t]{2,}", " ", salida or "").strip()
        self._ultimo_error = None
        return Redaccion(texto, PROVEEDOR, self.cfg.remote_model, ms, False, "modo_abierto_remoto", finish_reason=fin)

    def rechazar(self) -> None:
        """La salida llegó pero el router la rechazó por una señal: /health pasa a estado error (design.md D8)."""
        self._ultimo_error = "remoto_salida_rechazada"

    def _fallo(self, codigo: str, t0: float) -> Redaccion:
        self._ultimo_error = codigo
        if codigo == "remoto_auth":
            self._bloqueado = True
        ms = int((time.perf_counter() - t0) * 1000)
        # La llamada se intentó: se informa el modelo configurado y el código real (remoto_error, remoto_auth,
        # remoto_limite o remoto_timeout), no «no_disponible».
        return Redaccion("", PROVEEDOR, self.cfg.remote_model or MODELO_NO_DISPONIBLE, ms, True, codigo, codigo)
