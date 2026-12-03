"""Router de modelos del modo abierto sin evidencia (design.md D6 y D8; spec router-de-modelos).

Solo decide quién produce la respuesta general del modo abierto. El modo evidencia nunca pasa por aquí.

- local_only: el local; si no hay salida válida, mensaje controlado.
- remote_only: solo el remoto; nunca el local.
- auto: el local primero si la entrada estimada más ATENEA_LLM_MAX_TOKENS cabe en
  ATENEA_LOCAL_PRESUPUESTO_TOKENS (o si la variable no existe); el remoto si se excede o si el local se
  rechaza por una señal. Con el presupuesto excedido y sin remoto disponible, el local
  (presupuesto_excedido_sin_remoto). El local nunca se llama después del remoto.

Cada salida se valida con las señales de app/senales.py, que son heurísticas: no garantizan veracidad.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

from .config import Config
from .llm import SISTEMA_ABIERTO, ProveedorLocal, Redaccion
from .remote import ProveedorRemoto
from .senales import detectar


@dataclass
class Plan:
    modo_router: str
    orden: list[str]
    motivo: str
    tokens_estimados: int | None = None
    presupuesto: int | None = None
    metodo_estimacion: str | None = None  # "tokenize" o "caracteres" (estimado=true)
    notas: list[str] = field(default_factory=list)

    def resumen(self) -> str:
        partes = [f"modo_router={self.modo_router}", f"orden={'>'.join(self.orden) or 'ninguno'}",
                  f"motivo={self.motivo}"]
        if self.tokens_estimados is not None:
            partes.append(f"tokens_estimados={self.tokens_estimados}")
            partes.append(f"metodo_estimacion={self.metodo_estimacion}")
            if self.metodo_estimacion == "caracteres":
                partes.append("estimado=true")
        partes.append(f"presupuesto={self.presupuesto if self.presupuesto is not None else 'no_configurado'}")
        return " | ".join(partes + self.notas)


@dataclass
class Resultado:
    """Salida del router: la redacción aceptada (o None) y todos los intentos, en orden.

    Con los intentos, el flujo distingue un local rechazado por una señal (el modelo sí respondió) de un local
    que no estaba disponible, y un remoto que falló de uno que respondió y se rechazó.
    """
    aceptada: Redaccion | None
    intentos: list[Redaccion] = field(default_factory=list)

    @property
    def ultimo(self) -> Redaccion | None:
        return self.intentos[-1] if self.intentos else None


class Router:
    def __init__(self, cfg: Config, local: ProveedorLocal, remoto: ProveedorRemoto | None,
                 titulos: list[str] | tuple[str, ...] = ()):
        self.cfg, self.local, self.remoto, self.titulos = cfg, local, remoto, tuple(titulos)

    # ------------------------------------------------------------------ decisión
    def _remoto_disponible(self) -> bool:
        return self.remoto is not None and self.remoto.disponible()

    def estimar_tokens(self, pregunta: str) -> tuple[int, str]:
        """Tokens de entrada (prompt de sistema más pregunta): /tokenize si responde; si no, por caracteres."""
        texto = SISTEMA_ABIERTO + "\n" + pregunta
        n = self.local.tokenizar(texto) if self.cfg.llm_enabled else None
        if n is not None:
            return n, "tokenize"
        return math.ceil(len(texto) / self.cfg.caracteres_por_token), "caracteres"

    def planificar(self, pregunta: str) -> Plan:
        modo = self.cfg.router_mode
        if modo == "remote_only":
            if self._remoto_disponible():
                return Plan(modo, ["remoto"], "remote_only")
            return Plan(modo, [], "remoto_no_disponible")
        if modo != "auto":  # local_only y cualquier valor desconocido se tratan como local_only
            return Plan("local_only", ["local"], "local_only")

        presupuesto = self.cfg.local_presupuesto_tokens
        tokens, metodo = self.estimar_tokens(pregunta)
        total = tokens + self.cfg.llm_max_tokens
        remoto = self._remoto_disponible()
        if presupuesto is None:
            plan = Plan(modo, ["local"] + (["remoto"] if remoto else []), "presupuesto_no_configurado")
        elif total <= presupuesto:
            plan = Plan(modo, ["local"] + (["remoto"] if remoto else []), "presupuesto_local")
        elif remoto:
            plan = Plan(modo, ["remoto"], "presupuesto_excedido")
        else:
            plan = Plan(modo, ["local"], "presupuesto_excedido_sin_remoto")
        plan.tokens_estimados, plan.metodo_estimacion, plan.presupuesto = total, metodo, presupuesto
        return plan

    # ------------------------------------------------------------------ ejecución
    def responder(self, pregunta: str, plan: Plan,
                  registrar: Callable[[str, Redaccion], None]) -> Resultado:
        """Ejecuta el plan. Devuelve la primera salida válida (o ninguna) y todos los intentos.

        `registrar(nodo, redaccion)` deja el paso y la inferencia en la traza con el motivo final.
        Una salida local válida se acepta antes de llamar al remoto, y el local nunca se llama después del remoto.
        """
        resultado = Resultado(None)
        intento = 0
        for proveedor in plan.orden:
            intento += 1
            if proveedor == "local":
                red = self.local.conversar_libre(pregunta)
                nodo = "generar_abierto"
            else:
                red = self.remoto.conversar(pregunta)
                nodo = "generar_abierto_remoto"
            resultado.intentos.append(red)
            # Fallo de llamada (no disponible, error, timeout): no hay salida que validar.
            if red.error_codigo or red.modelo == "no_disponible":
                registrar(nodo, red)
                continue
            senal = detectar(red.texto, pregunta, finish_reason=red.finish_reason,
                             repeticion_min=self.cfg.senal_repeticion_min, titulos=self.titulos)
            if senal:
                red.motivo = f"{proveedor}_rechazado:{senal}"
                red.fallback = True
                if proveedor == "remoto":
                    self.remoto.rechazar()
                registrar(nodo, red)
                continue
            red.motivo = plan.motivo if intento == 1 else f"{proveedor}_tras_rechazo"
            red.fallback = intento > 1
            registrar(nodo, red)
            resultado.aceptada = red
            return resultado
        return resultado
