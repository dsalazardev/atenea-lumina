"""Extrae el corpus D01-D12 y las preguntas P01-P12 del cuaderno ejecutado de M03.

Solo lee el cuaderno de A; escribe únicamente backend/data/corpus.json en B.
No ejecuta código del cuaderno: interpreta las asignaciones con ast.literal_eval.

Uso:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\extraer_corpus.py [ruta_al_cuaderno]
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

RAIZ_B = Path(__file__).resolve().parents[1]  # carpeta backend
RAIZ_A = Path.home() / "OneDrive" / "Escritorio" / "Modelos de lenguaje e IA generativa"
PATRON_CUADERNO = (
    "Módulo 03*/03 - Actividades/Entrega en el aula/Entrega_Mision_03/"
    "ATENEA_RAG_M03_V3_ejecutado.ipynb"
)
CELDA_DOCS = 5
CELDA_PREGUNTAS = 15
SALIDA = RAIZ_B / "data" / "corpus.json"


def localizar_cuaderno(argv: list[str]) -> Path:
    if len(argv) > 1:
        return Path(argv[1])
    candidatos = sorted(RAIZ_A.glob(PATRON_CUADERNO))
    if not candidatos:
        raise SystemExit(f"No se encontró el cuaderno de M03 con el patrón {PATRON_CUADERNO} en {RAIZ_A}")
    return candidatos[0]


def literal_asignado(fuente: str, nombre: str):
    """Devuelve el valor literal asignado a `nombre` en el código de una celda."""
    for nodo in ast.parse(fuente).body:
        if isinstance(nodo, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == nombre for t in nodo.targets
        ):
            return ast.literal_eval(nodo.value)
    raise SystemExit(f"La celda no contiene una asignación literal a {nombre}")


def solo_codigo(fuente: str) -> str:
    """Descarta líneas de visualización (pandas/display) que no son literales."""
    return "\n".join(
        linea for linea in fuente.splitlines()
        if not linea.lstrip().startswith(("display(", "print("))
    )


def main(argv: list[str]) -> int:
    cuaderno = localizar_cuaderno(argv)
    nb = json.loads(cuaderno.read_text(encoding="utf-8"))
    celdas = nb["cells"]

    docs = literal_asignado(solo_codigo("".join(celdas[CELDA_DOCS]["source"])), "DOCS")
    fuente_p = "".join(celdas[CELDA_PREGUNTAS]["source"])
    corte = fuente_p.find("def ")
    preguntas = literal_asignado(solo_codigo(fuente_p[:corte] if corte > 0 else fuente_p), "PREGUNTAS")

    ids = [d["id"] for d in docs]
    esperados = [f"D{i:02d}" for i in range(1, 13)]
    if ids != esperados:
        raise SystemExit(f"Se esperaban {esperados} y se encontraron {ids}")

    salida = {
        "fuente": {
            "cuaderno": cuaderno.name,
            "modulo": "M03",
            "celda_documentos": CELDA_DOCS,
            "celda_preguntas": CELDA_PREGUNTAS,
        },
        "documentos": [
            {k: d[k] for k in ("id", "titulo", "estado", "tema", "texto")} for d in docs
        ],
        "preguntas_calibracion": [
            {"id": p["id"], "q": p["q"], "respondible": bool(p.get("respondible"))}
            for p in preguntas
        ],
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Documentos: {len(salida['documentos'])} | Preguntas de calibración: {len(salida['preguntas_calibracion'])}")
    print(f"Escrito: {SALIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
