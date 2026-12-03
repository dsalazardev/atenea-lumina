"""Modelos Pydantic de los contratos de docs/ARQUITECTURA.md §5 (recortados al slice)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ChatEntrada(BaseModel):
    # La longitud (1-500) se valida en el flujo para devolver 400 mensaje_vacio / mensaje_largo.
    mensaje: str
    # "evidencia" (predeterminado) o "abierto"; se valida en el flujo para devolver 422 modo_invalido.
    modo: str = "evidencia"


class Cita(BaseModel):
    doc_id: str
    titulo: str
    fragmento_id: str
    texto: str


class Fuente(BaseModel):
    """Entrada del panel «Fuentes del Instituto». No es una cita: la evidencia citada está en citas[]."""
    doc_id: str
    titulo: str
    fragmento_id: str
    citada: bool


class AccionPropuesta(BaseModel):
    herramienta: str
    destinatario: str
    asunto: str
    cuerpo: str


class ChatSalida(BaseModel):
    consulta_id: str
    traza_id: str
    respuesta: str
    abstenida: bool
    motivo_abstencion: str | None
    citas: list[Cita]
    # Obligatorio (design.md D14): [] sin evidencia, en abstención, en modo abierto y en reglas.
    fuentes: list[Fuente]
    proveedor: str
    modelo: str
    requiere_aprobacion: bool
    aprobacion_id: str | None
    latencia_ms: int
    accion_propuesta: AccionPropuesta | None = None
    # saludo | capacidades | agradecimiento | despedida | conversacion | consulta_documental | calculo |
    # redactar_correo | abierto | sugerencias | aclaracion | limite
    intencion: str
    # True solo en una respuesta general (modo auto o abierto): no se basa en los documentos y no lleva cita.
    sin_evidencia: bool = False
    # Modo con el que se atendió: auto | evidencia | abierto.
    modo: str = "evidencia"
    # Motivo del proveedor en una respuesta general: presupuesto, local_rechazado:<señal>, remoto_error, etc.
    motivo_proveedor: str | None = None
    # reglas | rag_cita | abstencion | limite | local_ok | remoto_ok | local_rechazado | remoto_rechazado |
    # remoto_error | local_error | no_disponible
    desenlace: str = "reglas"
    # True si hubo más de un intento de proveedor (el primero no dio una salida válida).
    fallback: bool = False


class AprobarEntrada(BaseModel):
    consulta_id: str
    aprobacion_id: str
    decision: str  # "aprobar" | "denegar"; se valida en el flujo para devolver 422 decision_invalida
    motivo: str | None = None


class AprobarSalida(BaseModel):
    consulta_id: str
    aprobacion_id: str
    estado: str
    resultado: str | None
    traza_id: str


class Error(BaseModel):
    codigo: str
    mensaje: str
    traza_id: str | None = None


Traza = dict[str, Any]
