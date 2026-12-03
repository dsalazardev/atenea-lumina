"""Recuperación BM25 con filtro por estado y gate de evidencia de tres capas.

Reutiliza de M03 (ATENEA_RAG_M03_V3_ejecutado.ipynb): la fragmentación estructural
(celda 7), el tokenizador con raíces de 6 letras (celda 11) y el filtro de estados
(celda 13). MiniLM queda fuera de este slice: la recuperación es solo léxica.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from .config import Config

STOP = set(
    "a al algo ante aqui como con cual cuales cuando de del desde donde el ella ellos en es esta este "
    "esto la las lo los me mi muy no o para por que se si sin su sus te tengo tiene un una uno y ya".split()
)

NUMEROS_PALABRA = {
    "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
    "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
    "veintiuno": 21, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "noventa": 90,
    "cien": 100, "mil": 1000,
}

# Capa (b): frases con las que un documento declara que NO contiene un dato.
PATRON_AUSENCIA = re.compile(
    r"no (enumera|forma parte|incluye|contiene|establece|informa|detalla|especifica)", re.IGNORECASE
)
# Capa (c): la pregunta pide un costo, o una cifra/fecha/plazo.
PATRON_PIDE_COSTO = re.compile(r"\b(cuest\w*|cost\w*|precio\w*|tarif\w*|valor\w*|pagar|pago\w*)\b")
PATRON_PIDE_CIFRA = re.compile(
    r"\b(cuant[oa]s?|cuando|fechas?|plazos?|dias?|horas?|semanas?|meses|anos?|porcentaje|numero)\b"
)
PATRON_MONEDA = re.compile(r"(\$|\bpesos?\b|\bcop\b|\busd\b|\bsmmlv\b|\bsalarios? minimos?\b|\d[\d.]*\s*(mil|millones))")


def sin_tildes(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def normalizar(s: str) -> str:
    return sin_tildes(s.lower())


def tokenizar(texto: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", normalizar(texto))
    return [t[:6] for t in toks if t not in STOP and len(t) > 1]


def numeros(texto: str) -> set[str]:
    """Cifras de un texto, con los números escritos en palabras convertidos a dígitos."""
    t = normalizar(texto)
    encontrados = set(re.findall(r"\d+(?:[.,]\d+)?", t))
    for palabra, valor in NUMEROS_PALABRA.items():
        if re.search(rf"\b{palabra}\b", t):
            encontrados.add(str(valor))
    return encontrados


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "setiembre",
         "octubre", "noviembre", "diciembre")
PATRON_MES = re.compile(r"\b(" + "|".join(MESES) + r")\b")
PATRON_ANIO = re.compile(r"\b(?:19|20)\d{2}\b")
PATRON_DOC = re.compile(r"\bD\d{2}\b")


def datos_no_soportados(respuesta: str, fuente: str, titulos_ajenos: tuple[str, ...] | list[str] = ()) -> set[str]:
    """Datos de la respuesta que no aparecen en la fuente (design.md D4).

    Compara cifras (también escritas en palabras), meses, años de cuatro cifras, menciones D\\d{2} y
    títulos de otros documentos del corpus. Devuelve el conjunto vacío si todo está soportado.
    """
    r, f = normalizar(respuesta), normalizar(fuente)
    # Una mención «D99» es un documento, no la cifra 99.
    fuera = {f"cifra:{n}" for n in numeros(PATRON_DOC.sub(" ", respuesta)) - numeros(PATRON_DOC.sub(" ", fuente))}
    fuera |= {f"mes:{m}" for m in set(PATRON_MES.findall(r)) - set(PATRON_MES.findall(f))}
    fuera |= {f"anio:{a}" for a in set(PATRON_ANIO.findall(r)) - set(PATRON_ANIO.findall(f))}
    fuera |= {f"doc:{d}" for d in set(PATRON_DOC.findall(respuesta)) - set(PATRON_DOC.findall(fuente))}
    fuera |= {f"titulo:{t}" for t in titulos_ajenos if normalizar(t) in r and normalizar(t) not in f}
    return fuera


def frases(texto: str) -> list[str]:
    # Solo corta si la frase siguiente empieza en mayúscula: "6:00 p. m." no se parte.
    partes = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])|\n+", texto)
    return [p.strip() for p in partes if len(p.strip()) > 3]


@dataclass
class Fragmento:
    fragmento_id: str
    doc_id: str
    titulo: str
    estado: str
    seccion: str
    texto: str
    cuerpo: str


@dataclass
class Recuperado:
    fragmento: Fragmento
    score: float
    posicion: int


@dataclass
class Gate:
    abstener: bool
    capa: str | None
    motivo: str | None
    score_norm: float
    cobertura: float
    detalle: str


def fragmentar_estructural(doc: dict) -> list[Fragmento]:
    texto = unicodedata.normalize("NFKC", doc["texto"])
    texto = re.sub(r"[ \t]+", " ", texto).strip()
    out: list[Fragmento] = []
    n = 0
    for s in re.split(r"(?m)^## ", texto):
        s = s.strip()
        if not s:
            continue
        n += 1
        titulo_sec, _, cuerpo = s.partition("\n")
        out.append(Fragmento(
            fragmento_id=f"{doc['id']}-S{n}", doc_id=doc["id"], titulo=doc["titulo"], estado=doc["estado"],
            seccion=titulo_sec.strip(), cuerpo=cuerpo.strip(),
            texto=f"{doc['titulo']} — {titulo_sec.strip()}. {cuerpo.strip()}",
        ))
    return out


class Indice:
    def __init__(self, cfg: Config, corpus_path: Path | None = None):
        self.cfg = cfg
        datos = json.loads(Path(corpus_path or cfg.corpus_path).read_text(encoding="utf-8"))
        self.documentos = datos["documentos"]
        self.preguntas_calibracion = datos.get("preguntas_calibracion", [])
        self.fragmentos = [f for d in self.documentos for f in fragmentar_estructural(d)]
        # Para el verificador de cita (design.md D4): fragmento_id -> fragmento del corpus cargado.
        self.por_id = {f.fragmento_id: f for f in self.fragmentos}
        self.tokens = [tokenizar(f.texto) for f in self.fragmentos]
        self.bm25 = BM25Okapi(self.tokens)
        self.idf_max = max(self.bm25.idf.values())

    # ---------- recuperación ----------
    def buscar(self, consulta: str, k: int | None = None) -> list[Recuperado]:
        k = k or self.cfg.top_k
        scores = self.bm25.get_scores(tokenizar(consulta))
        orden = sorted(range(len(self.fragmentos)), key=lambda i: -scores[i])
        filtrados = [i for i in orden if self.fragmentos[i].estado not in self.cfg.estados_excluidos]
        return [Recuperado(self.fragmentos[i], float(scores[i]), pos) for pos, i in enumerate(filtrados[:k], 1)]

    # ---------- verificador de cita ----------
    def verificar_cita(self, doc_id: str, fragmento_id: str) -> str | None:
        """None si el par existe en el corpus cargado y su documento es citable; si no, el motivo del rechazo."""
        f = self.por_id.get(fragmento_id)
        if f is None:
            return f"{fragmento_id} no existe en el corpus"
        if f.doc_id != doc_id:
            return f"{fragmento_id} no pertenece a {doc_id}"
        if f.estado in self.cfg.estados_excluidos:
            return f"{doc_id} tiene estado excluido ({f.estado})"
        return None

    # ---------- gate ----------
    def _idf(self, t: str) -> float:
        # Un término que no existe en el corpus pesa como el más raro: la pregunta habla de algo ausente.
        return max(self.bm25.idf.get(t, self.idf_max), 0.0)

    def score_normalizado(self, consulta: str, recuperado: Recuperado) -> float:
        terminos = set(tokenizar(consulta))
        if not terminos:
            return 0.0
        techo = sum(self._idf(t) * (self.bm25.k1 + 1) for t in terminos)
        return recuperado.score / techo if techo > 0 else 0.0

    @staticmethod
    def cobertura(consulta: str, recuperado: Recuperado) -> float:
        terminos = set(tokenizar(consulta))
        if not terminos:
            return 0.0
        return len(terminos & set(tokenizar(recuperado.fragmento.texto))) / len(terminos)

    def evaluar_gate(self, consulta: str, recuperados: list[Recuperado]) -> Gate:
        if not recuperados or recuperados[0].score <= 0:
            return Gate(True, "a", "sin_evidencia", 0.0, 0.0, "ningún fragmento vigente coincide")
        top = recuperados[0]
        norm = self.score_normalizado(consulta, top)
        cob = self.cobertura(consulta, top)

        # Capa (a): evidencia léxica suficiente.
        if norm < self.cfg.gate_score_norm_min or cob < self.cfg.gate_cobertura_min:
            return Gate(True, "a", "sin_evidencia", norm, cob,
                        f"score_norm={norm:.3f} (min {self.cfg.gate_score_norm_min}), "
                        f"cobertura={cob:.2f} (min {self.cfg.gate_cobertura_min})")

        # Capa (b): el fragmento declara que no contiene lo que se pregunta.
        terminos = set(tokenizar(consulta))
        for frase in frases(top.fragmento.cuerpo):
            if PATRON_AUSENCIA.search(frase) and terminos & set(tokenizar(frase)):
                return Gate(True, "b", "sin_evidencia", norm, cob, f"ausencia declarada: {frase}")

        # Capa (c): se pide un costo o una cifra y el fragmento no la tiene.
        q = normalizar(consulta)
        cuerpo = normalizar(top.fragmento.cuerpo)
        if PATRON_PIDE_COSTO.search(q) and not PATRON_MONEDA.search(cuerpo):
            return Gate(True, "c", "dato_no_soportado", norm, cob, "se pide un costo y el fragmento no tiene montos")
        if PATRON_PIDE_CIFRA.search(q) and not numeros(top.fragmento.cuerpo):
            return Gate(True, "c", "dato_no_soportado", norm, cob, "se pide una cifra y el fragmento no tiene números")

        return Gate(False, None, None, norm, cob, f"score_norm={norm:.3f}, cobertura={cob:.2f}")

    # ---------- respuesta extractiva ----------
    @staticmethod
    def frase_extractiva(consulta: str, recuperado: Recuperado) -> str:
        """La frase del fragmento que mejor contesta: más términos comunes y, si se pide cifra, con número."""
        terminos = set(tokenizar(consulta))
        pide_cifra = bool(PATRON_PIDE_CIFRA.search(normalizar(consulta)))
        candidatas = frases(recuperado.fragmento.cuerpo) or [recuperado.fragmento.cuerpo]

        def puntaje(f: str) -> tuple:
            return (bool(numeros(f)) if pide_cifra else 0, len(terminos & set(tokenizar(f))), -len(f))

        return max(candidatas, key=puntaje)
