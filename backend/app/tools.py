"""Herramientas del workflow por reglas.

Reutiliza de M06 (ATENEA_Agente_M06_ejecutado.ipynb): `calcular` sin eval y la
validación de argumentos (celda 17), y el enrutamiento por reglas (celda 24).
`redactar_correo` es simulado: produce un borrador y nunca envía nada.
"""
from __future__ import annotations

import ast
import operator
import re
import unicodedata

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}

PATRON_DESTINATARIO = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
PATRON_CORREO_VALIDO = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PATRON_INTENCION_CORREO = re.compile(r"\b(correo|e-?mail)\b")
PATRON_ARITMETICA = re.compile(r"[\(\d][\d.\s+\-*/()x]*[*/+\-x][\d.\s+\-*/()x]*\d")
PATRON_INTENCION_CALCULO = re.compile(r"\b(calcula\w*|cuanto es|cuanto da|resultado de|opera\w*)\b")


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _ev(n):
    if isinstance(n, ast.Expression):
        return _ev(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
        v = _ev(n.operand)
        return v if isinstance(n.op, ast.UAdd) else -v
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow) and (abs(b) > 10 or abs(a) > 1e6):
            raise ValueError("potencia demasiado grande")
        return OPS[type(n.op)](a, b)
    raise ValueError("expresión no permitida")


def calcular(expresion: str) -> str:
    e = expresion.replace("×", "*").replace("÷", "/").replace("x", "*").replace(" ", "")
    if len(e) > 80:
        raise ValueError("expresión demasiado larga")
    v = _ev(ast.parse(e, mode="eval"))
    return str(int(v)) if float(v).is_integer() else f"{v:.6g}"


def redactar_correo(destinatario: str, asunto: str, cuerpo: str) -> str:
    """Simulado: devuelve el borrador. No hay SMTP ni ningún envío real."""
    return f"BORRADOR (no enviado) -> Para: {destinatario} | Asunto: {asunto} | Cuerpo: {cuerpo}"


def validar_correo(args: dict) -> tuple[bool, str]:
    for campo, maximo in (("destinatario", 80), ("asunto", 120), ("cuerpo", 600)):
        valor = args.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            return False, f"falta el argumento obligatorio: {campo}"
        if len(valor) > maximo:
            return False, f"{campo} excede {maximo} caracteres"
    if not PATRON_CORREO_VALIDO.fullmatch(args["destinatario"]):
        return False, "destinatario no es un correo válido"
    return True, "ok"


def propuesta_correo(mensaje: str) -> dict:
    m = PATRON_DESTINATARIO.search(mensaje)
    destinatario = m.group(0).rstrip(".") if m else ""
    a = re.search(r"asunto\s*:?\s*(.+)$", mensaje, re.IGNORECASE)
    asunto = a.group(1).strip().rstrip(".") if a else "Consulta"
    cuerpo = (f"Cordial saludo. Escribo para hacer una consulta sobre: {asunto}. "
              "Quedo atento a su respuesta. (Borrador generado por ATENEA Lumina.)")
    return {"destinatario": destinatario, "asunto": asunto[:120], "cuerpo": cuerpo}


# ---------------------------------------------------------------------------- intenciones conversacionales
# Frases de cortesía reconocidas (texto normalizado: minúsculas, sin tildes ni signos).
# Orden = prioridad cuando aparecen varias ("gracias, adiós" -> despedida).
INTENCIONES_CONVERSACION: tuple[tuple[str, str], ...] = (
    ("capacidades", r"que (puedes|sabes) hacer|para que sirves|como funcionas|que eres|quien eres|"
                    r"en que (me )?puedes ayudar|que haces|ayuda"),
    ("despedida", r"adios|hasta luego|hasta pronto|hasta manana|nos vemos|chao|chau"),
    ("agradecimiento", r"muchas gracias|mil gracias|gracias"),
    ("saludo", r"buenos d[ií]as|buen d[ií]a|buenas tardes|buenas noches|buenas|hola|holis|holi|hey|ey|saludos"),
    ("conversacion", r"como estas|como vas|que tal|ok|okay|vale|perfecto|entendido|de acuerdo|muy bien|genial|"
                     r"listo|bien|(?:ja|je|ji)+"),
)
# Palabras que pueden acompañar a la cortesía sin convertirla en una pregunta.
RELLENO = re.compile(r"\b(atenea|lumina|y|pues|bueno|por favor|tu|usted|amigo|amiga|que)\b")


def _sin_signos(mensaje: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", _norm(mensaje))).strip()


def _colapsar(texto: str) -> str:
    """Reduce letras repetidas a una: «holaaa» -> «hola», «buenasss» -> «buenas». Solo sirve para reconocer
    cortesía y sugerencias por reglas; la búsqueda documental no la usa."""
    return re.sub(r"([a-zñ])\1+", r"\1", texto)


def intencion_conversacional(mensaje: str) -> str | None:
    """Devuelve la intención si el mensaje es SOLO cortesía; None si además pide algo.

    "hola" -> saludo. "Holaaa" -> saludo (letras repetidas). "hola, ¿cuánto cuesta homologar?" -> None: la
    pregunta tiene prioridad.
    """
    resto = _colapsar(_sin_signos(mensaje))
    if not resto:
        return None
    encontradas = []
    for intencion, patron in INTENCIONES_CONVERSACION:
        nuevo = re.sub(rf"\b({patron})\b", " ", resto)
        if nuevo != resto:
            encontradas.append(intencion)
            resto = nuevo
    resto = RELLENO.sub(" ", resto).strip()
    return encontradas[0] if encontradas and not resto else None


# Saludo inicial tolerante a letras repetidas («Holaaa, ¿...?», «Buenasss, ...»).
PATRON_SALUDO_INICIAL = re.compile(
    r"^\s*[¡!]*\s*(?:buen[oa]s+\s+(?:d[ií]as|tardes|noches)|buen\s+d[ií]a|h+o+l+[ai]+s*|b+u+e+n+a+s+|h?e+y+|"
    r"saludos)\b[\s,.;:!¡]*", re.IGNORECASE)


def quitar_saludo(mensaje: str) -> str:
    """Quita un saludo inicial ("hola, ¿...?") para que no cuente como término de búsqueda."""
    limpio = PATRON_SALUDO_INICIAL.sub("", mensaje)
    return limpio.strip() or mensaje


# Intención «sugerencias» (interfaz-de-chat). Coincidencia completa sobre el texto normalizado, para que
# «¿Qué puedo preguntar sobre la homologación?» siga siendo consulta documental.
PATRON_SUGERENCIAS = re.compile(
    r"(?:hola |buenas )?(?:que (?:mas )?(?:puedo|podria) preguntar(?:te|le)?(?: aqui)?|"
    r"que preguntas (?:puedo|podria) hacer(?:te|le)?(?: aqui)?|dame (?:algunos |unos )?ejemplos(?: de preguntas)?|"
    r"no se que preguntar(?:te|le)?)")
# Lista fija de ejemplos respondibles, tomados del núcleo v1 (backend\data\evaluacion.json) entre los que
# devuelven cita correcta en docs\evidencias\evaluacion_rag_2026-12-03_fase2.json: N01, N03, N05, N08, N15, N20.
EJEMPLOS_SUGERENCIAS = (
    "¿Qué día inicia el período académico 2026-1?",
    "¿Cuántos libros puedo tener en préstamo en la biblioteca?",
    "¿En qué horario atiende la biblioteca?",
    "¿Desde qué opción del portal solicito un certificado de estudios?",
    "¿Qué es una homologación de asignaturas?",
    "¿Desde dónde se hace la inscripción ordinaria de asignaturas?",
)


def es_sugerencias(mensaje: str) -> bool:
    return bool(PATRON_SUGERENCIAS.fullmatch(_colapsar(_sin_signos(mensaje))))


# Petición de buscar en internet: un verbo de búsqueda y un destino web. «¿Qué es internet?» no entra.
PATRON_PIDE_WEB = re.compile(
    r"\b(?:busca\w*|googlea\w*|consulta\w*|revisa\w*|mira\w*|averigua\w*|navega\w*)\b[^.?!]*"
    r"\b(?:internet|google|la web|en linea|online|la red)\b")


def pide_internet(mensaje: str) -> bool:
    return bool(PATRON_PIDE_WEB.search(_norm(mensaje)))


FILAS_TECLADO = ("qwertyuiop", "asdfghjklñ", "zxcvbnm")


def _tecleo_al_azar(palabra: str) -> bool:
    """«asdf», «qwer», «jklñ»: cuatro letras seguidas de una fila del teclado, o una palabra sin vocales."""
    if not re.search(r"[aeiouy]", palabra):
        return True
    for fila in FILAS_TECLADO:
        for f in (fila, fila[::-1]):
            if any(f[i:i + 4] in palabra for i in range(len(f) - 3)):
                return True
    return False


def es_aclaracion(mensaje: str) -> bool:
    """Mensaje no comprensible por reglas: sin letras («???», «123») o hecho solo de tecleo al azar («asdf»).

    No intenta entender nada más: una frase rara con palabras reales va al modo abierto, no aquí.
    """
    letras = [re.sub(r"[^a-zñ]", "", w) for w in _sin_signos(mensaje).split()]
    letras = [w for w in letras if w]
    if not letras:
        return True
    return all(_tecleo_al_azar(w) for w in letras)


def respuesta_sugerencias() -> str:
    lineas = "\n".join(f"- {e}" for e in EJEMPLOS_SUGERENCIAS)
    return ("Puedo responder preguntas sobre los 12 documentos del Instituto (calendario, biblioteca, portal, "
            f"inscripción, homologación, certificados). Por ejemplo:\n{lineas}")


def enrutar(mensaje: str, modo: str = "evidencia") -> str:
    """Workflow por reglas (M06 celda 24, ampliado).

    Orden (spec entrada-universal): sugerencias -> lista fija; correo -> aprobación; aritmética -> calcular;
    solo cortesía -> conversación; pide buscar en internet -> límite declarado; tecleo al azar o sin letras ->
    aclaración; resto -> consulta, que el flujo clasifica como institucional (RAG) o general (modo abierto).
    Ninguna frase no vacía termina en abstención documental solo por no ser reconocida.
    """
    o = _norm(mensaje)
    if es_sugerencias(mensaje):
        return "sugerencias"
    if PATRON_INTENCION_CORREO.search(o) or PATRON_DESTINATARIO.search(mensaje):
        return "redactar_correo"
    m = PATRON_ARITMETICA.search(mensaje)
    if m:
        # Evita confundir "2026-1" o "12-23" dentro de una pregunta con una operación:
        # se calcula si hay intención explícita o si el mensaje es casi solo la expresión.
        sin_espacios = re.sub(r"\s", "", mensaje)
        proporcion = len(re.sub(r"\s", "", m.group(0))) / max(1, len(sin_espacios))
        if PATRON_INTENCION_CALCULO.search(o) or proporcion >= 0.6:
            return "calcular"
    if intencion_conversacional(mensaje):
        return "conversar"
    if pide_internet(mensaje):
        return "limite_web"
    if es_aclaracion(mensaje):
        return "aclaracion"
    return "consulta"


def expresion_aritmetica(mensaje: str) -> str | None:
    m = PATRON_ARITMETICA.search(mensaje)
    return m.group(0) if m else None
