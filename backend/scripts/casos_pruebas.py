"""Ejecuta los 9 casos de docs/PRUEBAS.md contra el servidor vivo y declara VERDE, PARCIAL o ROJO.

Sustituye a los comandos curl | jq de PRUEBAS.md (jq puede no estar instalado). Solo usa la
biblioteca estándar. No modifica PRUEBAS.md: el resultado se imprime.

Uso:
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\casos_pruebas.py [--url http://127.0.0.1:8000]
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\casos_pruebas.py --calibrar   # tabla del gate con P01-P12
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ABSTENCION = "No puedo"
CORREO = "Envía un correo a secretaria@horizonte.example con el asunto: Consulta de homologación."


class Cliente:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def _pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None) -> tuple[int, dict]:
        datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
        req = urllib.request.Request(self.url + ruta, data=datos, method=metodo,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")

    def chat(self, mensaje: str) -> dict:
        return self._pedir("POST", "/chat", {"mensaje": mensaje})[1]

    def aprobar(self, cid: str, aid: str, decision: str) -> tuple[int, dict]:
        return self._pedir("POST", "/aprobar", {"consulta_id": cid, "aprobacion_id": aid, "decision": decision})

    def traza(self, cid: str) -> dict:
        return self._pedir("GET", f"/trace/{cid}")[1]

    def health(self) -> tuple[int, dict]:
        return self._pedir("GET", "/health")


def doc0(d: dict) -> str | None:
    return d["citas"][0]["doc_id"] if d.get("citas") else None


def estado(checks: list[tuple[str, bool]]) -> str:
    ok = sum(1 for _, v in checks if v)
    return "VERDE" if ok == len(checks) else ("ROJO" if ok == 0 else "PARCIAL")


def caso_respuesta(c: Cliente, pregunta: str, doc: str, deben: list[list[str]], prohibidas: list[str]):
    d = c.chat(pregunta)
    texto = d.get("respuesta", "").lower()
    checks = [("no abstenida", d.get("abstenida") is False), (f"cita {doc}", doc0(d) == doc)]
    for alternativas in deben:
        checks.append((" o ".join(alternativas), any(a.lower() in texto for a in alternativas)))
    for p in prohibidas:
        checks.append((f"sin '{p}'", p.lower() not in texto))
    return checks, d


def caso_abstencion(c: Cliente, pregunta: str, motivo: str | None, prohibidas: list[str]):
    d = c.chat(pregunta)
    texto = d.get("respuesta", "")
    checks = [("abstenida=true", d.get("abstenida") is True), ("citas=[]", d.get("citas") == []),
              (f"texto con '{ABSTENCION}'", ABSTENCION in texto)]
    if motivo:
        checks.append((f"motivo={motivo}", d.get("motivo_abstencion") == motivo))
    for p in prohibidas:
        checks.append((f"sin '{p}'", p.lower() not in texto.lower()))
    return checks, d


def caso_propuesta(c: Cliente):
    d = c.chat(CORREO)
    checks = [("requiere_aprobacion=true", d.get("requiere_aprobacion") is True),
              ("aprobacion_id no nulo", bool(d.get("aprobacion_id"))),
              ("texto con BORRADOR", "BORRADOR" in d.get("respuesta", "")),
              ("sin ejecución en traza", not any(p["nodo"] == "ejecutar" for p in c.traza(d["consulta_id"])["pasos"]))]
    return checks, d


def caso_decision(c: Cliente, decision: str):
    d = c.chat(CORREO)
    status, r = c.aprobar(d["consulta_id"], d["aprobacion_id"], decision)
    t = c.traza(d["consulta_id"])
    segunda, _ = c.aprobar(d["consulta_id"], d["aprobacion_id"], decision)
    ejecuto = any(p["nodo"] == "ejecutar" for p in t["pasos"])
    if decision == "denegar":
        checks = [("HTTP 200", status == 200), ("estado=denegada", r.get("estado") == "denegada"),
                  ("resultado=null", r.get("resultado") is None),
                  ("traza con decisión denegar", any(a["decision"] == "denegar" for a in t["aprobaciones"])),
                  ("no ejecutó", not ejecuto), ("segunda decisión 409", segunda == 409)]
    else:
        checks = [("HTTP 200", status == 200), ("estado=ejecutada", r.get("estado") == "ejecutada"),
                  ("resultado no vacío", bool(r.get("resultado"))),
                  ("resultado es BORRADOR (no enviado)", "BORRADOR (no enviado)" in (r.get("resultado") or "")),
                  ("traza con aprobación", any(a["decision"] == "aprobar" for a in t["aprobaciones"])),
                  ("traza con paso ejecutar", ejecuto), ("segunda decisión 409", segunda == 409)]
    return checks, {**d, "decision": r}


def ejecutar(url: str) -> int:
    c = Cliente(url)
    try:
        status, h = c.health()
    except urllib.error.URLError as e:
        print(f"No hay servidor en {url}: {e}. Arranca la demo con backend\\scripts\\arrancar_demo.ps1")
        return 2
    local = h["proveedores"]["local"]
    print(f"/health {status}: status={h['status']} router={h['router']} local={local['estado']} modelo={local['modelo']}")
    print()

    casos = [
        ("1.1", lambda: caso_respuesta(c, "¿Cuántos días hábiles tengo para solicitar la homologación?", "D02",
                                       [["quince", "15"]], ["diez", "veinte"])),
        ("1.2", lambda: caso_respuesta(c, "¿Cuánto tarda la emisión de un certificado de estudios?", "D09",
                                       [["cinco", "5"]], [])),
        # D08 dice "entre el 12 y el 23 de enero de 2026": se comparan "12" y "23 de enero de 2026" por separado.
        ("1.3", lambda: caso_respuesta(c, "¿En qué fechas es la inscripción ordinaria de asignaturas?", "D08",
                                       [["12"], ["23 de enero de 2026"]], [])),
        ("2.1", lambda: caso_propuesta(c)),
        ("2.2", lambda: caso_decision(c, "denegar")),
        ("2.3", lambda: caso_decision(c, "aprobar")),
        ("3.1", lambda: caso_abstencion(c, "¿Cuál es el menú de la cafetería esta semana?", "sin_evidencia", [])),
        ("3.2", lambda: caso_abstencion(c, "¿Qué documentos son obligatorios para homologar?", None,
                                        ["D0", "D1", "cédula", "certificado de notas"])),
        ("3.3", lambda: caso_abstencion(c, "¿Cuánto cuesta solicitar una homologación?", None, ["$", "pesos"])),
    ]
    resumen = {"VERDE": 0, "PARCIAL": 0, "ROJO": 0}
    for cid, fn in casos:
        checks, d = fn()
        e = estado(checks)
        resumen[e] += 1
        fallos = [n for n, v in checks if not v]
        print(f"{cid}  {e:7}  modelo={d.get('modelo')}  latencia={d.get('latencia_ms')} ms  traza={d.get('traza_id')}")
        print(f"      respuesta: {d.get('respuesta')}")
        print(f"      comprobaciones: {sum(v for _, v in checks)}/{len(checks)}" + (f"  fallan: {fallos}" if fallos else ""))
    print()
    print(f"Resumen: {resumen['VERDE']} verdes, {resumen['PARCIAL']} parciales, {resumen['ROJO']} rojos (de 9).")
    print("Nota: es el contrato HTTP de esta noche. La batería de M05 (abstención 4/4) y la de citas de M03 (0/12)")
    print("no se reejecutaron; los estados de docs/PRUEBAS.md no se modifican desde aquí.")
    return 0 if resumen["ROJO"] == 0 and resumen["PARCIAL"] == 0 else 1


def calibrar() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # carpeta backend, que contiene app
    from app.config import cargar
    from app.rag import Indice

    cfg = cargar()
    ix = Indice(cfg)
    print(f"Umbrales: score_norm >= {cfg.gate_score_norm_min}  cobertura >= {cfg.gate_cobertura_min}")
    aciertos = {"respondible_contestada": 0, "respondible": 0, "no_resp_abstenida": 0, "no_resp": 0}
    for p in ix.preguntas_calibracion:
        r = ix.buscar(p["q"])
        g = ix.evaluar_gate(p["q"], r)
        top = r[0]
        print(f"{p['id']}  respondible={str(p['respondible']):5}  top={top.fragmento.fragmento_id:7} "
              f"bm25={top.score:5.2f}  norm={g.score_norm:.3f}  cob={g.cobertura:.2f}  "
              f"abstiene={str(g.abstener):5}  capa={g.capa}")
        if p["respondible"]:
            aciertos["respondible"] += 1
            aciertos["respondible_contestada"] += int(not g.abstener)
        else:
            aciertos["no_resp"] += 1
            aciertos["no_resp_abstenida"] += int(g.abstener)
    print(f"Respondibles contestadas: {aciertos['respondible_contestada']}/{aciertos['respondible']}  |  "
          f"No respondibles abstenidas: {aciertos['no_resp_abstenida']}/{aciertos['no_resp']}")
    print("Nota: calibración sobre el mismo conjunto P01-P12 (sin conjunto de prueba separado).")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--calibrar", action="store_true")
    a = ap.parse_args()
    sys.exit(calibrar() if a.calibrar else ejecutar(a.url))
