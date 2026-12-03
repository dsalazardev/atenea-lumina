"""Persistencia SQLite (WAL) de consultas, recuperaciones, citas, pasos, inferencias y aprobaciones.

No se guarda el texto crudo de la consulta (solo SHA-256) ni claves (docs/ARQUITECTURA.md §6). Los datos
personales se enmascaran antes de escribir (redactar_pii); es mejor esfuerzo, no anonimato.
"""
from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS consultas (
    id TEXT PRIMARY KEY,
    creada_en TEXT NOT NULL,
    texto_hash TEXT NOT NULL,
    estado TEXT NOT NULL,
    respuesta_redactada TEXT,
    abstenida INTEGER NOT NULL DEFAULT 0,
    motivo TEXT,
    proveedor TEXT,
    modelo TEXT,
    latencia_ms INTEGER,
    modo TEXT
);
CREATE TABLE IF NOT EXISTS recuperaciones (
    id TEXT PRIMARY KEY,
    consulta_id TEXT NOT NULL REFERENCES consultas(id) ON DELETE CASCADE,
    doc_id TEXT NOT NULL,
    fragmento_id TEXT NOT NULL,
    score REAL NOT NULL,
    estado_doc TEXT NOT NULL,
    posicion INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS citas (
    id TEXT PRIMARY KEY,
    consulta_id TEXT NOT NULL REFERENCES consultas(id) ON DELETE CASCADE,
    doc_id TEXT NOT NULL,
    fragmento_id TEXT NOT NULL,
    titulo TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pasos (
    id TEXT PRIMARY KEY,
    consulta_id TEXT NOT NULL REFERENCES consultas(id) ON DELETE CASCADE,
    numero INTEGER NOT NULL,
    nodo TEXT NOT NULL,
    herramienta TEXT,
    argumentos_json TEXT,
    resultado TEXT,
    ms INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS aprobaciones (
    id TEXT PRIMARY KEY,
    paso_id TEXT NOT NULL UNIQUE REFERENCES pasos(id) ON DELETE CASCADE,
    estado TEXT NOT NULL CHECK (estado IN ('pendiente','ejecutada','denegada','expirada')),
    decision TEXT,
    creada_en TEXT NOT NULL,
    decidido_en TEXT
);
CREATE TABLE IF NOT EXISTS inferencias (
    id TEXT PRIMARY KEY,
    consulta_id TEXT NOT NULL REFERENCES consultas(id) ON DELETE CASCADE,
    paso_id TEXT REFERENCES pasos(id) ON DELETE SET NULL,
    proveedor TEXT NOT NULL,
    modelo TEXT NOT NULL,
    latencia_ms INTEGER NOT NULL DEFAULT 0,
    fallback INTEGER NOT NULL DEFAULT 0,
    motivo TEXT,
    error_codigo TEXT
);
CREATE INDEX IF NOT EXISTS ix_recuperaciones_consulta ON recuperaciones(consulta_id);
CREATE INDEX IF NOT EXISTS ix_citas_consulta ON citas(consulta_id);
CREATE INDEX IF NOT EXISTS ix_pasos_consulta ON pasos(consulta_id);
CREATE INDEX IF NOT EXISTS ix_inferencias_consulta ON inferencias(consulta_id);
"""

PATRON_CORREO = re.compile(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+")
PATRON_TELEFONO = re.compile(r"\+?\d[\d\s\-]{7,}\d")
# Enmascaramiento de datos personales (design.md D9). Mejor esfuerzo: no promete anonimato.
PATRON_DIRECCION = re.compile(
    r"\b(?:calle|cl|carrera|cra|kr|avenida|av|diagonal|dg|transversal|tv)\.?\s*\d+\s*[a-z]?\s*"
    r"(?:#|no\.?|n°|número|numero)\s*\d+\s*[a-z]?(?:\s*-\s*\d+)?", re.IGNORECASE)
PATRON_DOCUMENTO = re.compile(
    r"\b(?:c[eé]dula(?:\s+de\s+ciudadan[ií]a)?|c\.?c\.?|t\.?i\.?|tarjeta\s+de\s+identidad|pasaporte|"
    r"documento(?:\s+de\s+identidad)?)[\s:.#]*(?:[a-z]{1,3}[\s.\-]*)?(?:(?:n[uú]mero|no\.?|n°)[\s:.#]*)?"
    r"\d[\d.\s]{3,14}\d", re.IGNORECASE)
# Nombre propio solo tras «me llamo», «soy», «mi nombre es» o «de parte de»: palabras con mayúscula inicial.
PATRON_NOMBRE = re.compile(
    r"\b((?i:me llamo|mi nombre es|soy|de parte de))\s+"
    r"[A-ZÁÉÍÓÚÑ][a-záéíóúüñ]+(?:\s+(?:de\s+|del\s+)?[A-ZÁÉÍÓÚÑ][a-záéíóúüñ]+)*")


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def nuevo_id() -> str:
    return uuid.uuid4().hex


def redactar_pii(texto: str | None) -> str | None:
    if texto is None:
        return None
    # Orden: del marcador más específico al más general, para que un documento o una dirección no se
    # confundan con un teléfono.
    texto = PATRON_CORREO.sub("[correo]", texto)
    texto = PATRON_DIRECCION.sub("[direccion]", texto)
    texto = PATRON_DOCUMENTO.sub("[documento]", texto)
    texto = PATRON_NOMBRE.sub(lambda m: f"{m.group(1)} [nombre]", texto)
    return PATRON_TELEFONO.sub("[telefono]", texto)


# Marcador más las palabras que lo introducen («mi correo es [correo]», «cédula [documento]», «vivo en [direccion]»).
PATRON_CONTEXTO_PII = re.compile(
    r"(?:\b(?:mi|mis)\s+)?(?:\b(?:correo|e-?mail|n[uú]mero|tel[eé]fono|celular|c[eé]dula|documento|"
    r"direcci[oó]n|nombre)\s+)?(?:\b(?:es|son|vivo en|queda en)\s+)?"
    r"\[(?:correo|telefono|documento|direccion|nombre)\]", re.IGNORECASE)


def sin_datos_personales(texto: str) -> str:
    """Pregunta sin los datos personales ni las palabras que los presentan.

    La usa el bloqueo de temas del Instituto en modo abierto: «mi correo es …» no es un tema del corpus,
    aunque «correo» aparezca en D04 (design.md D9).
    """
    return PATRON_CONTEXTO_PII.sub(" ", redactar_pii(texto) or "")


class BaseDatos:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self._lock = threading.Lock()

    @contextmanager
    def conexion(self):
        with self._lock:
            con = sqlite3.connect(self.ruta, timeout=10)
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys = ON")
            try:
                yield con
                con.commit()
            except Exception:
                con.rollback()
                raise
            finally:
                con.close()

    def inicializar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self.conexion() as con:
            con.execute("PRAGMA journal_mode = WAL")
            con.executescript(ESQUEMA)
            # Migración aditiva (tarea 5.2): una base anterior no tiene consultas.modo.
            columnas = {r["name"] for r in con.execute("PRAGMA table_info(consultas)")}
            if "modo" not in columnas:
                con.execute("ALTER TABLE consultas ADD COLUMN modo TEXT")

    def ping(self) -> bool:
        try:
            with self.conexion() as con:
                con.execute("SELECT 1")
            return True
        except sqlite3.Error:
            return False

    # ---------- escritura ----------
    def crear_consulta(self, con, consulta_id: str, texto_hash: str, modo: str | None = None) -> None:
        con.execute(
            "INSERT INTO consultas (id, creada_en, texto_hash, estado, modo) VALUES (?, ?, ?, 'en_curso', ?)",
            (consulta_id, ahora(), texto_hash, modo),
        )

    def cerrar_consulta(self, con, consulta_id: str, *, estado: str, respuesta: str | None, abstenida: bool,
                        motivo: str | None, proveedor: str | None, modelo: str | None, latencia_ms: int) -> None:
        con.execute(
            "UPDATE consultas SET estado=?, respuesta_redactada=?, abstenida=?, motivo=?, proveedor=?, modelo=?, "
            "latencia_ms=? WHERE id=?",
            (estado, redactar_pii(respuesta), int(abstenida), motivo, proveedor, modelo, latencia_ms, consulta_id),
        )

    def agregar_recuperacion(self, con, consulta_id: str, doc_id: str, fragmento_id: str, score: float,
                             estado_doc: str, posicion: int) -> None:
        con.execute(
            "INSERT INTO recuperaciones VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nuevo_id(), consulta_id, doc_id, fragmento_id, round(score, 4), estado_doc, posicion),
        )

    def agregar_cita(self, con, consulta_id: str, doc_id: str, fragmento_id: str, titulo: str) -> None:
        con.execute("INSERT INTO citas VALUES (?, ?, ?, ?, ?)", (nuevo_id(), consulta_id, doc_id, fragmento_id, titulo))

    def agregar_paso(self, con, consulta_id: str, nodo: str, *, herramienta: str | None = None,
                     argumentos: dict | None = None, resultado: str | None = None, ms: int = 0) -> str:
        numero = con.execute("SELECT COALESCE(MAX(numero), 0) + 1 FROM pasos WHERE consulta_id=?",
                             (consulta_id,)).fetchone()[0]
        paso_id = nuevo_id()
        args = redactar_pii(json.dumps(argumentos, ensure_ascii=False)) if argumentos is not None else None
        con.execute(
            "INSERT INTO pasos VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (paso_id, consulta_id, numero, nodo, herramienta, args, redactar_pii(resultado), ms),
        )
        return paso_id

    def agregar_inferencia(self, con, consulta_id: str, paso_id: str | None, *, proveedor: str, modelo: str,
                           latencia_ms: int, fallback: bool, motivo: str | None, error_codigo: str | None) -> None:
        con.execute(
            "INSERT INTO inferencias VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nuevo_id(), consulta_id, paso_id, proveedor, modelo, latencia_ms, int(fallback), motivo, error_codigo),
        )

    def crear_aprobacion(self, con, paso_id: str) -> str:
        aprobacion_id = nuevo_id()
        con.execute(
            "INSERT INTO aprobaciones (id, paso_id, estado, creada_en) VALUES (?, ?, 'pendiente', ?)",
            (aprobacion_id, paso_id, ahora()),
        )
        return aprobacion_id

    # ---------- lectura ----------
    def obtener_aprobacion(self, con, consulta_id: str, aprobacion_id: str):
        return con.execute(
            "SELECT a.*, p.consulta_id FROM aprobaciones a JOIN pasos p ON p.id = a.paso_id "
            "WHERE a.id=? AND p.consulta_id=?",
            (aprobacion_id, consulta_id),
        ).fetchone()

    def resolver_aprobacion(self, con, aprobacion_id: str, estado: str, decision: str | None) -> bool:
        """Cambia el estado solo si sigue pendiente; devuelve False si otra decisión llegó antes."""
        cur = con.execute(
            "UPDATE aprobaciones SET estado=?, decision=?, decidido_en=? WHERE id=? AND estado='pendiente'",
            (estado, decision, ahora(), aprobacion_id),
        )
        return cur.rowcount == 1

    def actualizar_estado_consulta(self, con, consulta_id: str, estado: str) -> None:
        con.execute("UPDATE consultas SET estado=? WHERE id=?", (estado, consulta_id))

    def traza(self, consulta_id: str) -> dict | None:
        with self.conexion() as con:
            c = con.execute("SELECT * FROM consultas WHERE id=?", (consulta_id,)).fetchone()
            if c is None:
                return None
            filas = lambda sql: [dict(r) for r in con.execute(sql, (consulta_id,)).fetchall()]
            return {
                "consulta_id": c["id"],
                "traza_id": c["id"],
                "iniciada_en": c["creada_en"],
                "estado": c["estado"],
                "modo": c["modo"],
                "abstenida": bool(c["abstenida"]),
                "motivo": c["motivo"],
                "proveedor": c["proveedor"],
                "modelo": c["modelo"],
                "latencia_total_ms": c["latencia_ms"],
                "recuperaciones": filas(
                    "SELECT doc_id, fragmento_id, score, estado_doc, posicion FROM recuperaciones "
                    "WHERE consulta_id=? ORDER BY posicion"),
                "citas": filas("SELECT doc_id, fragmento_id, titulo FROM citas WHERE consulta_id=?"),
                "pasos": filas(
                    "SELECT numero, nodo, herramienta, argumentos_json, resultado, ms FROM pasos "
                    "WHERE consulta_id=? ORDER BY numero"),
                "inferencias": filas(
                    "SELECT proveedor, modelo, latencia_ms, fallback, motivo, error_codigo FROM inferencias "
                    "WHERE consulta_id=?"),
                "aprobaciones": filas(
                    "SELECT a.id AS aprobacion_id, a.estado, a.decision, a.creada_en, a.decidido_en "
                    "FROM aprobaciones a JOIN pasos p ON p.id = a.paso_id WHERE p.consulta_id=?"),
            }
