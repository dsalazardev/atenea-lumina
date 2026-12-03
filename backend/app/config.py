"""Configuración de ATENEA Lumina.

Precedencia: variable exportada en el proceso > backend\\.env > valor por defecto del código.
- cargar() lee backend\\.env (u otro archivo con ATENEA_ENV_FILE) con override=False, así que
  nunca pisa una variable que ya existe en el proceso. ATENEA_SKIP_DOTENV=1 omite el archivo.
- Si el archivo no existe, se sigue con el entorno y los valores por defecto.
- Nunca se imprimen ni se registran valores; la clave remota va en un Secreto que no se muestra.

Los umbrales del gate viven solo aquí (ver docs/ARQUITECTURA.md §7 y la calibración con P01-P12 de M03).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# RAIZ es la carpeta backend\ (data\corpus.json y data\atenea.db viven en backend\data\).
RAIZ = Path(__file__).resolve().parents[1]
ENV_FILE_DEFECTO = RAIZ / ".env"
FRONTEND_RAIZ = RAIZ.parent / "frontend"
FRONTEND_DIST = FRONTEND_RAIZ / "dist"      # build estático de Astro (npm run build); no se edita a mano
FRONTEND_LEGACY = FRONTEND_RAIZ / "legacy"  # HTML + CSS + JS anterior, respaldo de la demo


def elegir_frontend(forzado: str | None = None) -> tuple[str, Path]:
    """ATENEA_FRONTEND=dist|legacy fuerza una interfaz; por defecto, dist si existe su index.html, si no legacy."""
    forzado = (forzado if forzado is not None else os.environ.get("ATENEA_FRONTEND", "")).strip().lower()
    if forzado == "legacy":
        return "legacy", FRONTEND_LEGACY
    if forzado == "dist" or (FRONTEND_DIST / "index.html").is_file():
        return "dist", FRONTEND_DIST
    return "legacy", FRONTEND_LEGACY


VERSION = "0.1.0-demo-day"
TEXTO_ABSTENCION = "No puedo responder: no encuentro esa información en los documentos disponibles."
# Texto neutral del spec modo-abierto: no nombra un proveedor ni dice «no disponible», porque el modelo pudo
# haber respondido y haber sido rechazado por una señal. El motivo real va en motivo_proveedor.
TEXTO_ABIERTO_NO_DISPONIBLE = "No pude generar una respuesta válida ahora."
# Frase no reconocible (spec entrada-universal): se pide aclaración por reglas, nunca abstención documental.
TEXTO_ACLARACION = ("No entendí tu mensaje. Puedes preguntarme por trámites, plazos o servicios del Instituto, "
                    "escribir «¿Qué puedo preguntar?» para ver ejemplos o hacer una pregunta general.")
# Límite declarado: ATENEA no busca en internet en ningún modo.
TEXTO_SIN_WEB = ("No puedo buscar en internet: solo consulto los documentos locales del Instituto y, para preguntas "
                 "generales, un modelo de lenguaje sin acceso a la web.")
# Modo abierto ante un tema del Instituto: no se dan datos institucionales sin documento.
TEXTO_ABIERTO_INSTITUCIONAL = ("Esa pregunta es sobre el Instituto. En modo abierto no doy datos institucionales, "
                               "porque podría inventarlos; usa el modo Auto o Evidencia para responderla con los "
                               "documentos y su cita.")
# "evidencia" es el predeterminado de la API (los 9 casos y el Demo Day). La interfaz envía "auto".
MODOS = ("evidencia", "abierto", "auto")


def _bool(nombre: str, defecto: bool) -> bool:
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def _float(nombre: str, defecto: float) -> float:
    return float(os.environ.get(nombre, defecto))


def _int(nombre: str, defecto: int) -> int:
    return int(os.environ.get(nombre, defecto))


def _int_opcional(nombre: str) -> int | None:
    valor = os.environ.get(nombre, "").strip()
    return int(valor) if valor else None


def _str(nombre: str, defecto: str = "") -> str:
    return os.environ.get(nombre, defecto).strip()


def _ruta(nombre: str, defecto: Path) -> Path:
    """Una ruta relativa se resuelve contra backend\\, no contra la carpeta desde la que se arranca."""
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        return defecto
    ruta = Path(valor)
    return ruta if ruta.is_absolute() else RAIZ / ruta


class Secreto:
    """Envuelve un valor sensible: repr y str nunca lo muestran. Solo revelar() lo devuelve."""

    __slots__ = ("_valor",)

    def __init__(self, valor: str | None):
        self._valor = (valor or "").strip()

    def revelar(self) -> str:
        return self._valor

    def __bool__(self) -> bool:
        return bool(self._valor)

    def __repr__(self) -> str:
        return "Secreto('***')" if self._valor else "Secreto('')"

    __str__ = __repr__


def cargar_dotenv() -> Path | None:
    """Carga el archivo .env sin pisar el entorno del proceso. Devuelve la ruta cargada o None.

    No imprime nada: ni el contenido ni los valores.
    """
    if _bool("ATENEA_SKIP_DOTENV", False):
        return None
    ruta = Path(os.environ.get("ATENEA_ENV_FILE", "").strip() or ENV_FILE_DEFECTO)
    if not ruta.is_absolute():
        ruta = RAIZ / ruta
    if not ruta.is_file():
        return None
    load_dotenv(ruta, override=False, encoding="utf-8")
    return ruta


@dataclass(frozen=True)
class Config:
    # Rutas (relativas = respecto de backend\)
    db_path: Path = field(default_factory=lambda: _ruta("ATENEA_DB_PATH", RAIZ / "data" / "atenea.db"))
    corpus_path: Path = field(default_factory=lambda: _ruta("ATENEA_CORPUS_PATH", RAIZ / "data" / "corpus.json"))
    frontend: str = field(default_factory=lambda: _str("ATENEA_FRONTEND"))  # "", "dist" o "legacy"

    # Perfil de enrutamiento (docs/ARQUITECTURA.md ADR-12). router_mode=local_only apaga el remoto aunque esté
    # habilitado: es el perfil sin internet del Demo Day.
    router_mode: str = field(default_factory=lambda: _str("ATENEA_ROUTER_MODE", "local_only"))
    remote_enabled: bool = field(default_factory=lambda: _bool("ATENEA_REMOTE_ENABLED", False))

    # Proveedor remoto OpenCode Go (docs/VERIFICACION_PROVEEDOR.md): solo para el modo abierto.
    # La URL esperada termina en /inference/go/openai/v1; el cliente añade /chat/completions.
    remote_base_url: str = field(default_factory=lambda: _str("ATENEA_REMOTE_BASE_URL"))
    remote_model: str = field(default_factory=lambda: _str("ATENEA_REMOTE_MODEL"))
    remote_api_key: Secreto = field(default_factory=lambda: Secreto(os.environ.get("ATENEA_REMOTE_API_KEY")),
                                    repr=False)
    # Identificador de sesión x-opencode-session; si falta, el cliente genera uno por proceso. No se muestra.
    remote_session: str = field(default_factory=lambda: _str("ATENEA_REMOTE_SESSION"), repr=False)
    remote_timeout_s: float = field(default_factory=lambda: _float("ATENEA_REMOTE_TIMEOUT_S", 20.0))
    remote_max_tokens: int = field(default_factory=lambda: _int("ATENEA_REMOTE_MAX_TOKENS", 400))
    # User-Agent propio (docs/ARQUITECTURA.md §8.1, ATENEA_REMOTE_USER_AGENT).
    remote_user_agent: str = field(default_factory=lambda: _str("ATENEA_REMOTE_USER_AGENT", "ATENEA-Lumina/1.1"))

    # Router auto (design.md D6). Presupuesto de tokens de entrada más ATENEA_LLM_MAX_TOKENS para intentar
    # primero el local. Sin valor por defecto: si falta, no hay presupuesto y el local va primero.
    # Valor medido y propuesto: docs/evidencias/presupuesto_local_2026-12-03.json (campo propuesta).
    local_presupuesto_tokens: int | None = field(default_factory=lambda: _int_opcional("ATENEA_LOCAL_PRESUPUESTO_TOKENS"))
    # Caracteres por token para estimar si /tokenize no responde: mínimo medido (sobreestima tokens).
    # Origen: docs/evidencias/presupuesto_local_2026-12-03.json, propuesta.caracteres_por_token_estimacion_respaldo.
    caracteres_por_token: float = 3.15
    # Señal "repetitiva" (design.md D7): proporción mínima de trigramas de palabras distintos.
    # Origen: docs/evidencias/senales_local_2026-12-03.json, ATENEA_SENAL_REPETICION_MIN_propuesto (n=1 repetitiva).
    senal_repeticion_min: float = field(default_factory=lambda: _float("ATENEA_SENAL_REPETICION_MIN", 0.6))

    # Proveedor local llama.cpp (puerto de diseño 9931, docs/ARQUITECTURA.md §8.1)
    llm_enabled: bool = field(default_factory=lambda: _bool("ATENEA_LLM_ENABLED", True))
    local_base_url: str = field(default_factory=lambda: _str("ATENEA_LOCAL_BASE_URL", "http://127.0.0.1:9931/v1"))
    local_model: str = field(default_factory=lambda: _str("ATENEA_LOCAL_MODEL", "qwen2.5-0.5b-instruct-q8_0"))
    local_timeout_s: float = field(default_factory=lambda: _float("ATENEA_LOCAL_TIMEOUT_S", 20.0))
    health_timeout_s: float = field(default_factory=lambda: _float("ATENEA_HEALTH_TIMEOUT_S", 2.0))
    llm_max_tokens: int = field(default_factory=lambda: _int("ATENEA_LLM_MAX_TOKENS", 120))

    # Recuperación
    top_k: int = field(default_factory=lambda: _int("ATENEA_TOP_K", 4))
    estados_excluidos: tuple[str, ...] = ("Histórico", "No verificado", "Riesgo de seguridad")

    # Gate de evidencia, capa (a): calibrada el 2026-12-02 con P01-P12 de M03 (scripts/casos_pruebas.py --calibrar).
    # Regla: las 3 no respondibles (P03, P04, P10) deben abstenerse por alguna capa; con eso, maximizar respondibles.
    # Resultado de la calibración: 4/9 respondibles contestadas (P01, P05, P07, P08); 3/3 no respondibles abstenidas.
    # Cobertura subida de 0.50 a 0.60 tras un caso fuera de P01-P12 ("horario del gimnasio": cobertura 0.50, solo
    # "horario" está en el corpus). Las respondibles contestadas tienen cobertura >= 0.60; la calibración no cambia.
    # No es el 0,30 de M03: aquel umbral era similitud coseno de MiniLM (M03 celda 19), no BM25.
    gate_score_norm_min: float = field(default_factory=lambda: _float("ATENEA_GATE_SCORE_NORM_MIN", 0.12))
    gate_cobertura_min: float = field(default_factory=lambda: _float("ATENEA_GATE_COBERTURA_MIN", 0.60))

    # Aprobación humana (docs/ARQUITECTURA.md ADR-06)
    aprobacion_ttl_min: float = field(default_factory=lambda: _float("ATENEA_APROBACION_TTL_MIN", 10.0))
    mensaje_max: int = 500

    @property
    def remoto_configurado(self) -> bool:
        return bool(self.remote_api_key) and bool(self.remote_base_url) and bool(self.remote_model)


def cargar() -> Config:
    """Carga .env (si procede) y construye la configuración. El entorno del proceso tiene prioridad."""
    cargar_dotenv()
    return Config()
