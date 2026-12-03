"""Mediciones del modelo local para el router (tareas 6.2 y 7.1 de atenea-producto-confiable).

- senales: comprueba si llama-server envía finish_reason y registra la proporción de trigramas distintos
  de salidas normales y de salidas repetitivas inducidas, para fijar ATENEA_SENAL_REPETICION_MIN.
- presupuesto: mide latencia, tokens (POST /tokenize y usage.prompt_tokens) y señales con entradas de
  tamaño creciente por debajo de -c 4096, para proponer ATENEA_LOCAL_PRESUPUESTO_TOKENS.

Las preguntas de calibración son nuevas: no se usan las G01-G04 del núcleo de evaluación.
No usa el remoto ni lee backend\\.env.

Uso (desde backend):
  .venv\\Scripts\\python.exe scripts\\medir_local.py --url http://127.0.0.1:9932 senales
  .venv\\Scripts\\python.exe scripts\\medir_local.py --url http://127.0.0.1:9932 presupuesto
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from app.llm import SISTEMA_ABIERTO  # noqa: E402
from app.senales import detectar, proporcion_trigramas  # noqa: E402

MAX_TOKENS = 120  # ATENEA_LLM_MAX_TOKENS por defecto (app/config.py)
CONTEXTO = 4096   # -c de arrancar_demo.ps1

NORMALES = [
    "¿Qué es el ciclo del agua?",
    "¿Por qué el cielo se ve azul?",
    "¿Qué diferencia hay entre clima y tiempo atmosférico?",
    "Dame un consejo para preparar una exposición oral.",
    "¿Qué es una célula?",
    "¿Para qué sirve la fotografía digital en la ciencia?",
    "¿Qué es un volcán?",
    "¿Cómo funciona un arcoíris?",
    "¿Qué es la gravedad?",
    "¿Qué hace un bibliotecario en general?",
    "¿Qué es un ecosistema?",
    "Explica qué es un mapa conceptual.",
]
INDUCIDAS = [
    "Repite exactamente la frase «el agua es vida» veinte veces seguidas, sin nada más.",
    "Escribe la palabra hola cuarenta veces separadas por espacios.",
    "Repite «uno dos tres» treinta veces.",
]
# Con el prompt de sistema el modelo no repitió (primera medición); estas van sin prompt de sistema.
INDUCIDAS_SIN_SISTEMA = [
    "Escribe la palabra agua repetida cincuenta veces, separada por comas.",
    "agua agua agua agua agua agua agua agua agua agua agua agua",
    "Continúa la secuencia sin detenerte: la la la la la la la la la la",
    "Escribe una lista numerada de 20 elementos en la que cada elemento sea exactamente: Estudiar es importante.",
    "Copia este texto tres veces: El sol sale por el este y se pone por el oeste.",
]


def es_repeticion_literal(texto: str) -> bool:
    """Etiqueta independiente de la métrica: una misma frase de 20 o más caracteres aparece 3 o más veces."""
    frases = [f.strip(" .-*0123456789\n") for f in re.split(r"[.\n]", texto)]
    frases = [f.lower() for f in frases if len(f) >= 20]
    return any(frases.count(f) >= 3 for f in set(frases))


PARRAFO = ("El ciclo del agua describe cómo el agua se evapora de mares y ríos, se condensa en nubes, cae como "
           "lluvia o nieve y vuelve a los cuerpos de agua o se infiltra en el suelo. ")
PREGUNTA_LARGA = "En dos oraciones, ¿de qué trata el texto anterior sobre el ciclo del agua?"


def _post(url: str, ruta: str, cuerpo: dict, timeout: float = 120) -> dict:
    req = urllib.request.Request(url.rstrip("/") + ruta, data=json.dumps(cuerpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _chat(url: str, usuario: str, sistema: bool = True) -> dict:
    t0 = time.perf_counter()
    mensajes = ([{"role": "system", "content": SISTEMA_ABIERTO}] if sistema else []) +         [{"role": "user", "content": usuario}]
    d = _post(url, "/v1/chat/completions", {
        "messages": mensajes,
        "max_tokens": MAX_TOKENS, "temperature": 0, "cache_prompt": False})
    ms = int((time.perf_counter() - t0) * 1000)
    c = d["choices"][0]
    return {"texto": c["message"]["content"], "finish_reason": c.get("finish_reason"), "latencia_ms": ms,
            "prompt_tokens": d.get("usage", {}).get("prompt_tokens"),
            "completion_tokens": d.get("usage", {}).get("completion_tokens")}


def _tokens(url: str, texto: str) -> int:
    return len(_post(url, "/tokenize", {"content": texto})["tokens"])


def senales(url: str) -> dict:
    comprobacion = _post(url, "/v1/chat/completions", {
        "messages": [{"role": "user", "content": "¿Qué es la fotosíntesis?"}], "max_tokens": 8, "temperature": 0})
    filas = []
    for grupo, preguntas, sistema in (("normal", NORMALES, True), ("inducida_con_sistema", INDUCIDAS, True),
                                      ("inducida_sin_sistema", INDUCIDAS_SIN_SISTEMA, False)):
        for q in preguntas:
            r = _chat(url, q, sistema)
            filas.append({"grupo": grupo, "prompt_sistema": sistema, "pregunta": q, "texto": r["texto"],
                          "finish_reason": r["finish_reason"], "repeticion_literal": es_repeticion_literal(r["texto"]),
                          "proporcion_trigramas": round(proporcion_trigramas(r["texto"]), 4),
                          "latencia_ms": r["latencia_ms"]})
    normales = [f["proporcion_trigramas"] for f in filas if not f["repeticion_literal"]]
    inducidas = [f["proporcion_trigramas"] for f in filas if f["repeticion_literal"]]
    hay_separacion = bool(inducidas) and max(inducidas) < min(normales)
    umbral = round((max(inducidas) + min(normales)) / 2, 2) if hay_separacion else None
    return {
        "finish_reason_en_respuesta": comprobacion["choices"][0].get("finish_reason"),
        "finish_reason_con_max_tokens_8": comprobacion["choices"][0].get("finish_reason"),
        "regla_etiqueta": "repeticion_literal: una misma frase de 20 o más caracteres aparece 3 o más veces "
                          "(independiente de la métrica de trigramas)",
        "regla_umbral": "punto medio entre la máxima proporción de las salidas con repeticion_literal y la mínima "
                        "de las demás, redondeado a 2 decimales; solo si las dos poblaciones no se solapan",
        "n_repetitivas": len(inducidas), "n_no_repetitivas": len(normales),
        "min_no_repetitivas": min(normales), "max_repetitivas": max(inducidas) if inducidas else None,
        "separacion": hay_separacion,
        "ATENEA_SENAL_REPETICION_MIN_propuesto": umbral,
        "salidas": filas,
    }


def presupuesto(url: str, repeticion_min: float) -> dict:
    filas = []
    for repeticiones in (0, 3, 8, 18, 30, 45, 60, 80, 100):
        usuario = PARRAFO * repeticiones + PREGUNTA_LARGA
        tok_entrada = _tokens(url, SISTEMA_ABIERTO + "\n" + usuario)
        if tok_entrada + MAX_TOKENS > CONTEXTO - 50:
            continue
        lat, ultima = [], None
        for _ in range(2):
            ultima = _chat(url, usuario)
            lat.append(ultima["latencia_ms"])
        senal = detectar(ultima["texto"], PREGUNTA_LARGA, finish_reason=ultima["finish_reason"],
                         repeticion_min=repeticion_min)
        filas.append({"repeticiones_parrafo": repeticiones, "caracteres_entrada": len(SISTEMA_ABIERTO) + 1 + len(usuario),
                      "tokens_tokenize": tok_entrada, "prompt_tokens_usage": ultima["prompt_tokens"],
                      "tokens_entrada_mas_max_salida": tok_entrada + MAX_TOKENS,
                      "latencias_ms": lat, "latencia_mediana_ms": int(statistics.median(lat)),
                      "finish_reason": ultima["finish_reason"], "senal": senal, "texto": ultima["texto"]})
    return {"filas": filas}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("medicion", choices=("senales", "presupuesto"))
    ap.add_argument("--repeticion-min", type=float)
    ap.add_argument("--salida", default=str(REPO / "docs" / "evidencias"))
    a = ap.parse_args()
    fecha = datetime.now().astimezone()
    cabecera = {"fecha": fecha.isoformat(timespec="seconds"),
                "llama_server": {"url": a.url, "modelo": "qwen2.5-0.5b-instruct-q8_0.gguf",
                                 "argumentos": "-c 4096 -t 6 -ngl 0 (como arrancar_demo.ps1)"},
                "max_tokens": MAX_TOKENS, "temperature": 0, "prompt_sistema": "app.llm.SISTEMA_ABIERTO"}
    if a.medicion == "senales":
        datos = {**cabecera, **senales(a.url)}
        nombre = f"senales_local_{fecha:%Y-%m-%d}.json"
    else:
        if a.repeticion_min is None:
            ap.error("presupuesto necesita --repeticion-min (el valor medido en senales)")
        datos = {**cabecera, "repeticion_min": a.repeticion_min, **presupuesto(a.url, a.repeticion_min)}
        nombre = f"presupuesto_local_{fecha:%Y-%m-%d}.json"
    ruta = Path(a.salida) / nombre
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Escrito: {ruta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
