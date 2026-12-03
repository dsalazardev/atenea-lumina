"""Comando de evaluación documental de ATENEA (design.md D5, tarea 2.3).

En proceso, sin servidor HTTP. Por defecto es extractivo (sin modelo) y determinista; con --modelo local
usa llama-server en ATENEA_LOCAL_BASE_URL. El remoto queda siempre deshabilitado y no lee backend\\.env.

Uso (desde backend):
  .venv\\Scripts\\python.exe scripts\\evaluar_rag.py
  .venv\\Scripts\\python.exe scripts\\evaluar_rag.py --modelo local --sufijo antes_filtro

Escribe docs\\evidencias\\evaluacion_rag_<fecha>[_<modo>][_<sufijo>].json y .csv. Si el conjunto no
cumple el contrato (etiqueta, mínimo, hash o duplicado), termina con código 2 y no escribe métricas.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import shutil
import sys
import tempfile
from dataclasses import asdict
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent


def preparar_entorno(modelo: str, db_dir: str) -> None:
    os.environ["ATENEA_SKIP_DOTENV"] = "1"
    os.environ["ATENEA_DB_PATH"] = str(Path(db_dir) / "evaluacion.db")
    os.environ["ATENEA_ROUTER_MODE"] = "local_only"
    os.environ["ATENEA_REMOTE_ENABLED"] = "false"
    os.environ["ATENEA_LLM_ENABLED"] = "true" if modelo == "local" else "false"
    for var in ("ATENEA_REMOTE_API_KEY", "ATENEA_REMOTE_BASE_URL", "ATENEA_REMOTE_MODEL", "ATENEA_REMOTE_SESSION"):
        os.environ.pop(var, None)


def ejecutar(conjunto_path: Path, modelo: str) -> dict:
    sys.path.insert(0, str(BACKEND))
    from app.config import cargar
    from app.db import BaseDatos
    from app.evaluacion import (cargar_conjunto, evaluar_pregunta, hash_nucleo, metricas_documentales,
                                metricas_generales, validar)
    from app.flujo import Orquestador
    from app.llm import ProveedorLocal
    from app.rag import Indice

    cfg = cargar()
    indice = Indice(cfg)
    conjunto = cargar_conjunto(conjunto_path)
    validar(conjunto, indice)  # ErrorEvaluacion si falta etiqueta, mínimo, hash o hay duplicados

    db = BaseDatos(cfg.db_path)
    db.inicializar()
    llm = ProveedorLocal(cfg)
    estado_llm = llm.health(forzar=True)
    orq = Orquestador(cfg, db, indice, llm, None)

    filas = {s: [evaluar_pregunta(orq, indice, s, p) for p in conjunto[s]]
             for s in ("nucleo_fijo", "banco_abierto", "calibracion")}

    # Bloqueo de temas del Instituto en modo abierto: no respondibles documentales del núcleo.
    no_resp = [p for p in conjunto["nucleo_fijo"] if p["tipo"] == "documental" and p["respondible"] is False]
    bloqueadas = sum(1 for p in no_resp if orq.chat(p["q"], modo="abierto")["abstenida"])

    generales = metricas_generales(filas["nucleo_fijo"])
    generales["bloqueo_temas_instituto_modo_abierto"] = {
        "numerador": bloqueadas, "denominador": len(no_resp),
        "valor": round(bloqueadas / len(no_resp), 4) if no_resp else None}
    sin_etiqueta = [r.id for r, p in zip(filas["banco_abierto"], conjunto["banco_abierto"])
                    if p["tipo"] == "documental" and p.get("respondible") is None]
    return {
        "conjunto": (conjunto_path.relative_to(REPO).as_posix() if conjunto_path.is_relative_to(REPO)
                     else conjunto_path.name),
        "version_nucleo": conjunto["version_nucleo"],
        "hash_nucleo": hash_nucleo(conjunto["nucleo_fijo"]),
        "configuracion": {
            "modo": "extractivo" if modelo == "ninguno" else "modelo_local",
            "modelo_local": cfg.local_model if modelo == "local" else None,
            "estado_modelo_local": estado_llm.get("estado") if modelo == "local" else "deshabilitado",
            "router": cfg.router_mode, "remoto": "deshabilitado",
            "top_k": cfg.top_k, "gate_score_norm_min": cfg.gate_score_norm_min,
            "gate_cobertura_min": cfg.gate_cobertura_min, "estados_excluidos": list(cfg.estados_excluidos),
        },
        "oficial_nucleo_documental": metricas_documentales(filas["nucleo_fijo"]),
        "nucleo_general": generales,
        "banco_abierto": {**metricas_documentales(filas["banco_abierto"]), "sin_etiqueta": sin_etiqueta},
        "calibracion": metricas_documentales(filas["calibracion"]),
        "preguntas": [asdict(r) for s in ("nucleo_fijo", "banco_abierto", "calibracion") for r in filas[s]],
    }


def a_csv(informe: dict) -> str:
    campos = ["seccion", "id", "tipo", "respondible", "fragmento_esperado", "top", "rango", "abstenida", "motivo",
              "cita", "cita_correcta", "cita_invalida", "no_soportados", "sin_evidencia", "proveedor", "modelo"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    for p in informe["preguntas"]:
        w.writerow({**p, "top": "|".join(p["top"]), "no_soportados": "|".join(p["no_soportados"])})
    return buf.getvalue()


def resumen(informe: dict) -> str:
    o = informe["oficial_nucleo_documental"]
    lineas = [f"Núcleo v{informe['version_nucleo']} ({informe['hash_nucleo'][:12]}) · modo {informe['configuracion']['modo']}"]
    for k in ("recall_at_k", "precision_cita", "abstencion_correcta", "afirmaciones_no_soportadas",
              "citas_invalidas", "cobertura_respondibles"):
        lineas.append(f"  {k}: {o[k]['numerador']}/{o[k]['denominador']}")
    lineas.append(f"  mrr: {o['mrr']['valor']} (n={o['mrr']['denominador']})")
    g = informe["nucleo_general"]
    lineas.append(f"Generales: sin_evidencia {g['sin_evidencia_true']['numerador']}/{g['n']}, "
                  f"sin_citas {g['sin_citas']['numerador']}/{g['n']}, bloqueo instituto "
                  f"{g['bloqueo_temas_instituto_modo_abierto']['numerador']}/"
                  f"{g['bloqueo_temas_instituto_modo_abierto']['denominador']}")
    lineas.append(f"Banco abierto (aparte): sin etiqueta {informe['banco_abierto']['sin_etiqueta']}")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--conjunto", default=str(BACKEND / "data" / "evaluacion.json"))
    ap.add_argument("--modelo", choices=("ninguno", "local"), default="ninguno")
    ap.add_argument("--salida", default=str(REPO / "docs" / "evidencias"))
    ap.add_argument("--sufijo", default="")
    ap.add_argument("--fecha", default=date.today().isoformat())
    a = ap.parse_args(argv)

    tmp = tempfile.mkdtemp(prefix="atenea_eval_")
    try:
        preparar_entorno(a.modelo, tmp)
        from app.evaluacion import ErrorEvaluacion  # noqa: E402  (después de fijar el entorno)
        try:
            informe = ejecutar(Path(a.conjunto).resolve(), a.modelo)
        except ErrorEvaluacion as e:
            print(f"ERROR: conjunto de evaluación inválido; no se publican métricas oficiales: {e}", file=sys.stderr)
            return 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    nombre = f"evaluacion_rag_{a.fecha}" + ("_modelo_local" if a.modelo == "local" else "") + \
             (f"_{a.sufijo}" if a.sufijo else "")
    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / f"{nombre}.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (salida / f"{nombre}.csv").write_text(a_csv(informe), encoding="utf-8")
    print(resumen(informe))
    print(f"Escrito: {salida / nombre}.json y .csv")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(BACKEND))
    raise SystemExit(main())
