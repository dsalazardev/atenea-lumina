"""Aplicación FastAPI de ATENEA Lumina (slice del Demo Day).

Arranque, desde backend\\: .venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
/docs, /redoc y /openapi.json están desactivados: Swagger carga desde un CDN y la demo es sin internet.
"""
from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import VERSION, Config, cargar, elegir_frontend
from .db import BaseDatos
from .flujo import ErrorFlujo, Orquestador
from .llm import ProveedorLocal
from .rag import Indice
from .remote import ProveedorRemoto
from .schemas import AprobarEntrada, AprobarSalida, ChatEntrada, ChatSalida

log = logging.getLogger("atenea")
# Uvicorn ya configura "uvicorn.error"; así las líneas de acceso con request id salen en la consola de la demo.
log_http = logging.getLogger("uvicorn.error")

RUTAS_API = ("/chat", "/aprobar", "/trace/", "/health")
# Todo es del mismo origen: sin CDN, sin fuentes externas ni scripts en línea. data: solo para el favicon vacío.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'")
CABECERAS_SEGURIDAD = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Opener-Policy": "same-origin",
}


def _cache_control(ruta: str) -> str:
    if ruta.startswith(RUTAS_API):
        return "no-store"
    if ruta.startswith("/_astro/"):
        return "public, max-age=31536000, immutable"  # nombres con hash de Astro
    return "no-cache"


def create_app(cfg: Config | None = None, llm: ProveedorLocal | None = None,
               remoto: ProveedorRemoto | None = None) -> FastAPI:
    # cargar() lee backend\.env (override=False) antes de construir la configuración.
    cfg = cfg or cargar()
    frontend_nombre, frontend_dir = elegir_frontend(cfg.frontend)

    @asynccontextmanager
    async def ciclo(app: FastAPI):
        db = BaseDatos(cfg.db_path)
        db.inicializar()
        indice = Indice(cfg)
        proveedor = llm or ProveedorLocal(cfg)
        proveedor.health(forzar=True)
        # El arranque no comprueba la red (ADR-12): el remoto solo se llama al responder en modo abierto.
        prov_remoto = remoto or ProveedorRemoto(cfg)
        app.state.cfg, app.state.db, app.state.indice, app.state.llm = cfg, db, indice, proveedor
        app.state.remoto = prov_remoto
        app.state.orq = Orquestador(cfg, db, indice, proveedor, prov_remoto)
        yield

    app = FastAPI(title="ATENEA Lumina", version=VERSION, lifespan=ciclo,
                  docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def _cabeceras(request: Request, call_next):
        rid = uuid.uuid4().hex[:12]
        inicio = time.perf_counter()
        respuesta = await call_next(request)
        respuesta.headers["X-Request-Id"] = rid
        respuesta.headers["Cache-Control"] = _cache_control(request.url.path)
        for nombre, valor in CABECERAS_SEGURIDAD.items():
            respuesta.headers[nombre] = valor
        # Solo método, ruta y estado: nunca el cuerpo ni el texto de la consulta.
        log_http.info("rid=%s %s %s -> %s %d ms", rid, request.method, request.url.path, respuesta.status_code,
                      round((time.perf_counter() - inicio) * 1000))
        return respuesta

    def error(status: int, codigo: str, mensaje: str, traza_id: str | None = None) -> JSONResponse:
        return JSONResponse(status_code=status, content={"codigo": codigo, "mensaje": mensaje, "traza_id": traza_id})

    @app.exception_handler(ErrorFlujo)
    async def _error_flujo(_: Request, e: ErrorFlujo):
        return error(e.status, e.codigo, e.mensaje, e.traza_id)

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, e: RequestValidationError):
        return error(422, "validacion", "El cuerpo de la petición no cumple el contrato.")

    @app.exception_handler(Exception)
    async def _interno(_: Request, e: Exception):
        log.exception("error interno")
        return error(500, "error_interno", "Error interno; revisa la traza del servidor.")

    @app.post("/chat", response_model=ChatSalida)
    def chat(entrada: ChatEntrada, request: Request):
        return request.app.state.orq.chat(entrada.mensaje, entrada.modo)

    @app.post("/aprobar", response_model=AprobarSalida)
    def aprobar(entrada: AprobarEntrada, request: Request):
        return request.app.state.orq.aprobar(entrada.consulta_id, entrada.aprobacion_id, entrada.decision)

    @app.get("/trace/{consulta_id}")
    def trace(consulta_id: str, request: Request):
        return request.app.state.orq.traza(consulta_id)

    @app.get("/health")
    def health(request: Request):
        st = request.app.state
        local = st.llm.health()
        db_ok = st.db.ping()
        status = "ok" if local["estado"] == "ok" and db_ok else "degradado"
        return {
            "status": status,
            "router": st.cfg.router_mode,
            "proveedores": {
                "local": local,
                # estado, configurado, habilitado, modelo y ultimo_error: nunca la clave, la URL ni la sesión.
                "remoto": st.remoto.estado(),
            },
            "recuperacion": {"metodo": "bm25+filtro_estado", "documentos": len(st.indice.documentos),
                             "fragmentos": len(st.indice.fragmentos), "top_k": st.cfg.top_k},
            "gate": {"score_norm_min": st.cfg.gate_score_norm_min, "cobertura_min": st.cfg.gate_cobertura_min,
                     "capas": ["a_evidencia_lexica", "b_ausencia_declarada", "c_cifra_o_costo"]},
            "sqlite": "ok" if db_ok else "error",
            "frontend": frontend_nombre,
            "version": VERSION,
            "hora": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    # La interfaz estática va al final para no tapar las rutas de la API.
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
    return app


app = create_app()
