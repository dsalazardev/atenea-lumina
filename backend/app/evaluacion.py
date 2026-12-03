"""Conjunto de evaluación y métricas documentales (change atenea-producto-confiable, design.md D5).

- calibracion: P01-P12 de corpus.json con etiquetas; solo calibra umbrales del gate.
- nucleo_fijo: métricas oficiales; congelado, con version_nucleo y hash_nucleo.
- banco_abierto: seguimiento; puede tener preguntas sin etiqueta y nunca calibra umbrales.

Las métricas oficiales se calculan solo sobre las preguntas documentales del núcleo. Las generales
(modo abierto) se reportan aparte, sin promedios que mezclen ambas.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .rag import Indice, datos_no_soportados, normalizar

SECCIONES = ("calibracion", "nucleo_fijo", "banco_abierto")
TIPOS = ("documental", "general")
ESTADOS_CITABLES = ("Vigente", "Complementario")
MIN_RESPONDIBLES = 20
MIN_NO_RESPONDIBLES = 10


class ErrorEvaluacion(Exception):
    """El conjunto no cumple el contrato; no se publican métricas oficiales."""


def cargar_conjunto(ruta: Path) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def hash_nucleo(nucleo: list[dict]) -> str:
    """SHA-256 del núcleo serializado de forma canónica (claves ordenadas, sin espacios)."""
    canon = json.dumps(nucleo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _clave(q: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", normalizar(q)))


def validar(conjunto: dict, indice: Indice) -> None:
    """Comprueba etiquetas, secciones disjuntas, mínimos del núcleo y hash. Lanza ErrorEvaluacion."""
    errores: list[str] = []
    frag = {f.fragmento_id: f for f in indice.fragmentos}
    for s in SECCIONES:
        if not isinstance(conjunto.get(s), list):
            raise ErrorEvaluacion(f"falta la sección {s}")

    vistos: dict[str, str] = {}
    ids: set[str] = set()
    for s in SECCIONES:
        for p in conjunto[s]:
            pid = p.get("id", "?")
            if pid in ids:
                errores.append(f"id repetido: {pid}")
            ids.add(pid)
            k = _clave(p.get("q", ""))
            if k in vistos:
                errores.append(f"pregunta duplicada entre secciones: {pid} ({s}) y {vistos[k]}")
            vistos[k] = f"{pid} ({s})"
            if p.get("tipo") not in TIPOS:
                errores.append(f"{pid}: tipo inválido {p.get('tipo')!r}")
                continue
            if p["tipo"] == "general":
                if p.get("doc_esperado") or p.get("fragmento_esperado"):
                    errores.append(f"{pid}: una pregunta general no lleva documento esperado")
                continue
            resp = p.get("respondible")
            if resp is None and s != "banco_abierto":
                errores.append(f"{pid}: falta la etiqueta respondible")
            if resp is True:
                fid, did = p.get("fragmento_esperado"), p.get("doc_esperado")
                if not fid or not did:
                    errores.append(f"{pid}: respondible sin doc_esperado o fragmento_esperado")
                elif fid not in frag:
                    errores.append(f"{pid}: el fragmento {fid} no existe en el corpus")
                elif frag[fid].doc_id != did:
                    errores.append(f"{pid}: {fid} no pertenece a {did}")
                elif frag[fid].estado not in ESTADOS_CITABLES:
                    errores.append(f"{pid}: {fid} tiene estado {frag[fid].estado}, no citable")
            if resp is False and (p.get("doc_esperado") or p.get("fragmento_esperado")):
                errores.append(f"{pid}: no respondible con documento esperado")

    textos_corpus = {_clave(p["q"]) for p in indice.preguntas_calibracion}
    if {_clave(p["q"]) for p in conjunto["calibracion"]} != textos_corpus:
        errores.append("calibracion no coincide con preguntas_calibracion de corpus.json")

    doc = [p for p in conjunto["nucleo_fijo"] if p.get("tipo") == "documental"]
    n_si = sum(1 for p in doc if p.get("respondible") is True)
    n_no = sum(1 for p in doc if p.get("respondible") is False)
    if n_si < MIN_RESPONDIBLES:
        errores.append(f"nucleo_fijo: {n_si} respondibles documentales; mínimo {MIN_RESPONDIBLES}")
    if n_no < MIN_NO_RESPONDIBLES:
        errores.append(f"nucleo_fijo: {n_no} no respondibles documentales; mínimo {MIN_NO_RESPONDIBLES}")

    h = hash_nucleo(conjunto["nucleo_fijo"])
    if h != conjunto.get("hash_nucleo"):
        errores.append(f"el núcleo cambió y version_nucleo={conjunto.get('version_nucleo')} sigue igual: "
                       f"requiere una versión nueva y registrar hash_nucleo={h}")
    if errores:
        raise ErrorEvaluacion("; ".join(errores))


@dataclass
class Resultado:
    seccion: str
    id: str
    tipo: str
    respondible: bool | None
    fragmento_esperado: str | None
    top: list[str] = field(default_factory=list)
    rango: int | None = None
    abstenida: bool = False
    motivo: str | None = None
    cita: str | None = None
    cita_correcta: bool | None = None
    cita_invalida: bool | None = None
    no_soportados: list[str] = field(default_factory=list)
    sin_evidencia: bool = False
    proveedor: str = ""
    modelo: str = ""


def _fraccion(num: int, den: int) -> dict:
    return {"numerador": num, "denominador": den, "valor": round(num / den, 4) if den else None}


def evaluar_pregunta(orq, indice: Indice, seccion: str, p: dict) -> Resultado:
    frag = {f.fragmento_id: f for f in indice.fragmentos}
    res = Resultado(seccion, p["id"], p["tipo"], p.get("respondible"), p.get("fragmento_esperado"))
    modo = "abierto" if p["tipo"] == "general" else "evidencia"
    if p["tipo"] == "documental":
        res.top = [r.fragmento.fragmento_id for r in indice.buscar(p["q"])]
        if res.fragmento_esperado in res.top:
            res.rango = res.top.index(res.fragmento_esperado) + 1
    salida = orq.chat(p["q"], modo=modo)
    res.abstenida, res.motivo = salida["abstenida"], salida["motivo_abstencion"]
    res.sin_evidencia, res.proveedor, res.modelo = salida["sin_evidencia"], salida["proveedor"], salida["modelo"]
    if salida["citas"]:
        c = salida["citas"][0]
        res.cita = c["fragmento_id"]
        f = frag.get(c["fragmento_id"])
        res.cita_invalida = f is None or f.doc_id != c["doc_id"] or f.estado not in ESTADOS_CITABLES
        res.cita_correcta = res.cita == res.fragmento_esperado
        if f is not None:
            ajenos = [d["titulo"] for d in indice.documentos if d["id"] != f.doc_id]
            res.no_soportados = sorted(datos_no_soportados(salida["respuesta"], f.cuerpo, ajenos))
    return res


def metricas_documentales(rs: list[Resultado]) -> dict:
    doc = [r for r in rs if r.tipo == "documental"]
    si = [r for r in doc if r.respondible is True]
    no = [r for r in doc if r.respondible is False]
    respondidas = [r for r in doc if not r.abstenida and r.cita]
    mrr = sum(1 / r.rango for r in si if r.rango) / len(si) if si else None
    return {
        "recall_at_k": _fraccion(sum(1 for r in si if r.rango), len(si)),
        "mrr": {"valor": round(mrr, 4) if mrr is not None else None, "denominador": len(si)},
        "precision_cita": _fraccion(sum(1 for r in respondidas if r.cita_correcta), len(respondidas)),
        "abstencion_correcta": _fraccion(sum(1 for r in no if r.abstenida), len(no)),
        "afirmaciones_no_soportadas": _fraccion(sum(1 for r in respondidas if r.no_soportados), len(respondidas)),
        "citas_invalidas": _fraccion(sum(1 for r in respondidas if r.cita_invalida), len(respondidas)),
        "cobertura_respondibles": _fraccion(sum(1 for r in si if not r.abstenida), len(si)),
    }


def metricas_generales(rs: list[Resultado]) -> dict:
    gen = [r for r in rs if r.tipo == "general"]
    return {
        "n": len(gen),
        "sin_evidencia_true": _fraccion(sum(1 for r in gen if r.sin_evidencia), len(gen)),
        "sin_citas": _fraccion(sum(1 for r in gen if not r.cita), len(gen)),
    }
