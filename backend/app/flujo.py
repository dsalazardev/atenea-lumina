"""Orquestador del slice: workflow por reglas, gate, cita del programa, aprobación y traza.

Orden de una consulta (docs/ARQUITECTURA.md §7, adaptado):
validar -> enrutar -> recuperar -> gate (3 capas) -> redactar -> filtro de salida -> citar -> traza.
Sin evidencia no se llama al modelo.

Clasificación de toda entrada no vacía (spec entrada-universal), antes del RAG:
sugerencias -> correo -> cálculo -> cortesía -> internet (límite) -> aclaración -> consulta.

Modos de una consulta (campo "modo" de POST /chat; la API usa "evidencia" por defecto, la interfaz "auto"):
- evidencia: documentos y gate; sin evidencia, abstención. Solo modelo local; nunca el remoto.
- auto: si la pregunta comparte términos con el corpus es institucional y va al RAG (como evidencia);
  si no, es general y la responde el router de modelos sin cita y con sin_evidencia=true.
- abierto: solo respuestas generales; una pregunta institucional recibe un límite declarado, porque el
  modelo inventaría justo el dato del Instituto.
"""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime, timedelta, timezone

from . import tools
from .config import (MODOS, TEXTO_ABIERTO_INSTITUCIONAL, TEXTO_ABIERTO_NO_DISPONIBLE, TEXTO_ABSTENCION,
                     TEXTO_ACLARACION, TEXTO_SIN_WEB, Config)
from .db import BaseDatos, nuevo_id, sin_datos_personales
from .llm import MODELO_EXTRACTIVO, MODELO_NO_DISPONIBLE, PATRON_CITA_MODELO, ProveedorLocal
from .rag import Indice, datos_no_soportados
from .remote import ProveedorRemoto
from .router import Router


# Respuestas de cortesía: fijas, sin recuperación ni modelo, sin datos que puedan ser falsos.
RESPUESTAS_CONVERSACION = {
    "saludo": (
        "Hola, soy ATENEA, el asistente de orientación académica del Instituto Universitario Horizonte. "
        "Puedo responder preguntas sobre los documentos institucionales, siempre con la cita del documento, "
        "o darte una respuesta general marcada como sin evidencia documental. ¿En qué te ayudo?"
    ),
    "capacidades": (
        "Esto es lo que puedo hacer:\n"
        "- Responder preguntas sobre los documentos del Instituto (plazos, trámites, certificados, "
        "inscripciones). Cada respuesta lleva la cita del documento; si no hay evidencia, lo digo y no invento.\n"
        "- Preparar borradores de correo, que solo se ejecutan si los apruebas.\n"
        "- Hacer cálculos aritméticos sencillos.\n"
        "- Responder preguntas generales (modo Auto o Abierto) con un modelo de lenguaje, marcadas como sin "
        "evidencia documental. No busco en internet."
    ),
    "agradecimiento": "De nada. Si tienes otra pregunta sobre los documentos del Instituto, aquí estoy.",
    "despedida": "Hasta luego. Cuando necesites orientación académica, aquí estaré.",
    "conversacion": (
        "Aquí estoy. Puedes preguntarme por plazos, trámites o certificados del Instituto, "
        "o pedirme un borrador de correo."
    ),
}
INTENCION_POR_RUTA = {"sugerencias": "sugerencias", "redactar_correo": "redactar_correo", "calcular": "calculo",
                      "limite_web": "limite", "aclaracion": "aclaracion", "consulta": "consulta"}


class ErrorFlujo(Exception):
    def __init__(self, status: int, codigo: str, mensaje: str, traza_id: str | None = None):
        super().__init__(mensaje)
        self.status, self.codigo, self.mensaje, self.traza_id = status, codigo, mensaje, traza_id


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _proveedor_fallido(plan) -> str:
    """Proveedor que se informa con el mensaje controlado: el último que el plan intentó, o el del modo."""
    if plan.orden:
        return plan.orden[-1]
    return "remoto" if plan.modo_router == "remote_only" else "local"


class Orquestador:
    def __init__(self, cfg: Config, db: BaseDatos, indice: Indice, llm: ProveedorLocal,
                 remoto: ProveedorRemoto | None = None):
        self.cfg, self.db, self.indice, self.llm = cfg, db, indice, llm
        self.remoto = remoto  # solo modo abierto; el modo evidencia nunca lo usa
        # El router decide el proveedor del modo abierto sin evidencia (design.md D6).
        self.router = Router(cfg, llm, remoto, [d["titulo"] for d in indice.documentos])
        # Argumentos completos de acciones pendientes: solo en memoria (en SQLite van redactados).
        self._pendientes: dict[str, dict] = {}

    # ------------------------------------------------------------------ /chat
    def chat(self, mensaje: str, modo: str = "evidencia") -> dict:
        t0 = time.perf_counter()
        if not isinstance(mensaje, str) or not mensaje.strip():
            raise ErrorFlujo(400, "mensaje_vacio", "El mensaje no puede estar vacío.")
        if len(mensaje) > self.cfg.mensaje_max:
            raise ErrorFlujo(400, "mensaje_largo", f"El mensaje supera {self.cfg.mensaje_max} caracteres.")
        if modo not in MODOS:
            raise ErrorFlujo(422, "modo_invalido", "El modo debe ser 'auto', 'evidencia' o 'abierto'.")

        consulta_id = nuevo_id()
        texto_hash = hashlib.sha256(mensaje.encode("utf-8")).hexdigest()
        with self.db.conexion() as con:
            self.db.crear_consulta(con, consulta_id, texto_hash, modo)
            self.db.agregar_paso(con, consulta_id, "validar", resultado=f"{len(mensaje)} caracteres")
            # Clasificación antes del RAG (spec entrada-universal): correo, cálculo, cortesía, sugerencias,
            # internet y aclaración se resuelven por reglas; el resto es una consulta.
            ruta = tools.enrutar(mensaje, modo)
            intencion = tools.intencion_conversacional(mensaje) if ruta == "conversar" else INTENCION_POR_RUTA[ruta]
            # Solo la ruta, la intención y el modo: el texto crudo de la consulta no se guarda.
            self.db.agregar_paso(con, consulta_id, "enrutar", resultado=f"{ruta} | intencion={intencion} | modo={modo}")

            if ruta == "sugerencias":
                salida = self._sugerencias(con, consulta_id)
            elif ruta == "redactar_correo":
                salida = self._proponer_correo(con, consulta_id, mensaje)
            elif ruta == "calcular":
                salida = self._calcular(con, consulta_id, mensaje)
            elif ruta == "conversar":
                salida = self._conversar(con, consulta_id, intencion)
            elif ruta == "limite_web":
                salida = self._limite(con, consulta_id, TEXTO_SIN_WEB, "sin_busqueda_web", "limite")
            elif ruta == "aclaracion":
                self.db.agregar_paso(con, consulta_id, "aclaracion", resultado="mensaje no reconocible por reglas")
                salida = self._base(respuesta=TEXTO_ACLARACION, proveedor="reglas", modelo="reglas",
                                    intencion="aclaracion", desenlace="reglas", _estado="respondida")
            else:
                # Un saludo inicial ("hola, ¿...?") no debe contar como término de búsqueda.
                pregunta = tools.quitar_saludo(mensaje)
                salida = self._consulta(con, consulta_id, pregunta, modo)
            salida.setdefault("intencion", intencion)
            salida["modo"] = modo
            if "desenlace" not in salida:
                salida["desenlace"] = ("abstencion" if salida["abstenida"] else
                                       "rag_cita" if salida["citas"] else "reglas")
            # Desenlace distinguible en la traza: reglas, rag_cita, abstencion, limite, local_ok, local_rechazado,
            # remoto_ok, remoto_error, remoto_rechazado o no_disponible; más fallback y sin_evidencia.
            self.db.agregar_paso(
                con, consulta_id, "desenlace",
                resultado=(f"{salida['desenlace']} | fallback={str(salida['fallback']).lower()} | "
                           f"sin_evidencia={str(salida['sin_evidencia']).lower()}"
                           + (f" | motivo={salida['motivo_proveedor']}" if salida["motivo_proveedor"] else "")))

            latencia = _ms(t0)
            self.db.cerrar_consulta(
                con, consulta_id, estado=salida.pop("_estado"), respuesta=salida["respuesta"],
                abstenida=salida["abstenida"], motivo=salida["motivo_abstencion"], proveedor=salida["proveedor"],
                modelo=salida["modelo"], latencia_ms=latencia,
            )
        return {"consulta_id": consulta_id, "traza_id": consulta_id, "latencia_ms": latencia, **salida}

    def _base(self, **kw) -> dict:
        base = dict(respuesta="", abstenida=False, motivo_abstencion=None, citas=[], fuentes=[], proveedor="local",
                    modelo=MODELO_EXTRACTIVO, requiere_aprobacion=False, aprobacion_id=None, accion_propuesta=None,
                    sin_evidencia=False, motivo_proveedor=None, fallback=False)
        base.update(kw)
        return base

    def _limite(self, con, consulta_id: str, texto: str, motivo: str, intencion: str) -> dict:
        """Límite declarado por reglas (internet, o datos del Instituto en modo abierto): sin modelo ni web."""
        self.db.agregar_paso(con, consulta_id, "limite", resultado=motivo)
        return self._base(respuesta=texto, abstenida=True, motivo_abstencion=motivo, proveedor="reglas",
                          modelo="reglas", intencion=intencion, desenlace="limite", _estado="abstenida")

    def _es_institucional(self, con, consulta_id: str, pregunta: str) -> bool:
        """¿La pregunta toca el corpus? Se mide sin datos personales ni sus palabras de contexto (design.md D9).

        Comparte algún término con el fragmento mejor recuperado -> institucional. No se guardan recuperaciones:
        solo es una clasificación; el RAG, si corresponde, recupera de nuevo y lo registra.
        """
        tema = sin_datos_personales(pregunta)
        recs = self.indice.buscar(tema) if tema.strip() else []
        cobertura = self.indice.cobertura(tema, recs[0]) if recs else 0.0
        institucional = cobertura > 0
        self.db.agregar_paso(con, consulta_id, "clasificar",
                             resultado=f"{'institucional' if institucional else 'general'} (cobertura={cobertura:.2f})")
        return institucional

    def _consulta(self, con, consulta_id: str, pregunta: str, modo: str) -> dict:
        """Consulta que no resolvieron las reglas (spec entrada-universal):

        - evidencia: siempre RAG con gate; sin evidencia, abstención. Nunca el remoto.
        - auto: institucional -> RAG (solo local); general -> modo abierto con el router de modelos.
        - abierto: general -> modo abierto; institucional -> límite declarado, sin datos del Instituto.
        """
        if modo == "evidencia":
            return {**self._consultar(con, consulta_id, pregunta), "intencion": "consulta_documental"}
        if self._es_institucional(con, consulta_id, pregunta):
            if modo == "auto":
                return {**self._consultar(con, consulta_id, pregunta), "intencion": "consulta_documental"}
            return self._limite(con, consulta_id, TEXTO_ABIERTO_INSTITUCIONAL, "tema_institucional", "limite")
        return self._responder_abierto(con, consulta_id, pregunta)

    def _abstencion(self, con, consulta_id: str, motivo: str, detalle: str) -> dict:
        self.db.agregar_paso(con, consulta_id, "abstenerse", resultado=f"{motivo}: {detalle}")
        return self._base(respuesta=TEXTO_ABSTENCION, abstenida=True, motivo_abstencion=motivo, _estado="abstenida")

    def _conversar(self, con, consulta_id: str, intencion: str) -> dict:
        """Cortesía: respuesta fija. Sin recuperación, sin modelo, sin cita y sin abstención."""
        self.db.agregar_paso(con, consulta_id, "conversar", resultado=f"intencion={intencion}")
        return self._base(respuesta=RESPUESTAS_CONVERSACION[intencion], proveedor="reglas", modelo="conversacional",
                          _estado="respondida")

    def _sugerencias(self, con, consulta_id: str) -> dict:
        """«¿Qué puedo preguntar?»: lista fija por reglas, sin recuperación ni modelo, en ambos modos."""
        self.db.agregar_paso(con, consulta_id, "sugerencias", resultado=f"{len(tools.EJEMPLOS_SUGERENCIAS)} ejemplos")
        return self._base(respuesta=tools.respuesta_sugerencias(), proveedor="reglas", modelo="sugerencias",
                          _estado="respondida")

    def _registrar_abierto(self, con, consulta_id: str, nodo: str, red) -> None:
        # En la traza: proveedor, modelo, motivo y código de error. Nunca la clave, la URL ni el texto.
        paso = self.db.agregar_paso(con, consulta_id, nodo, resultado=f"{red.proveedor}:{red.modelo} ({red.motivo})",
                                    ms=red.latencia_ms)
        self.db.agregar_inferencia(con, consulta_id, paso, proveedor=red.proveedor, modelo=red.modelo,
                                   latencia_ms=red.latencia_ms, fallback=red.fallback, motivo=red.motivo,
                                   error_codigo=red.error_codigo)

    def _responder_abierto(self, con, consulta_id: str, mensaje: str) -> dict:
        """Modo abierto sin evidencia: el router elige el proveedor; sin salida válida, mensaje controlado.

        Nunca hay cita. Al remoto solo va la pregunta enmascarada; nunca documentos ni fragmentos.
        """
        plan = self.router.planificar(mensaje)
        self.db.agregar_paso(con, consulta_id, "router", resultado=plan.resumen())
        res = self.router.responder(mensaje, plan,
                                    lambda nodo, r: self._registrar_abierto(con, consulta_id, nodo, r))
        red = res.aceptada
        if red is not None:
            return self._base(respuesta=red.texto, proveedor=red.proveedor, modelo=red.modelo, sin_evidencia=True,
                              intencion="abierto", motivo_proveedor=red.motivo, fallback=red.fallback,
                              desenlace=f"{red.proveedor}_ok", _estado="respondida_sin_evidencia")
        # Sin salida válida: se informa el último intento tal como fue. Un modelo que respondió y se rechazó
        # conserva su nombre y el motivo (local_rechazado:<señal>); «no_disponible» queda solo para un
        # proveedor que de verdad no respondió o no estaba configurado.
        ultimo = res.ultimo
        if ultimo is None:
            proveedor, modelo, motivo = _proveedor_fallido(plan), MODELO_NO_DISPONIBLE, plan.motivo
            desenlace = "no_disponible"
        else:
            proveedor, modelo = ultimo.proveedor, ultimo.modelo
            if ultimo.error_codigo and modelo != MODELO_NO_DISPONIBLE:
                motivo, desenlace = ultimo.error_codigo, f"{proveedor}_error"
            elif modelo == MODELO_NO_DISPONIBLE:
                motivo, desenlace = f"{proveedor}_no_disponible", "no_disponible"
            else:
                motivo, desenlace = ultimo.motivo, f"{proveedor}_rechazado"
        return self._base(respuesta=TEXTO_ABIERTO_NO_DISPONIBLE, proveedor=proveedor, modelo=modelo,
                          sin_evidencia=True, intencion="abierto", motivo_proveedor=motivo,
                          fallback=len(res.intentos) > 1, desenlace=desenlace, _estado="respondida_sin_evidencia")

    def _consultar(self, con, consulta_id: str, mensaje: str) -> dict:
        t = time.perf_counter()
        recuperados = self.indice.buscar(mensaje)
        for r in recuperados:
            self.db.agregar_recuperacion(con, consulta_id, r.fragmento.doc_id, r.fragmento.fragmento_id, r.score,
                                         r.fragmento.estado, r.posicion)
        self.db.agregar_paso(con, consulta_id, "recuperar", herramienta="consultar_documento",
                             resultado=", ".join(f"{r.fragmento.fragmento_id}:{r.score:.2f}" for r in recuperados),
                             ms=_ms(t))

        gate = self.indice.evaluar_gate(mensaje, recuperados)
        self.db.agregar_paso(con, consulta_id, f"gate_capa_{gate.capa}" if gate.abstener else "gate",
                             resultado=("abstener" if gate.abstener else "evidencia_suficiente") + f" | {gate.detalle}")
        if gate.abstener:
            # Sin evidencia: abstención directa, sin llamar al modelo.
            return self._abstencion(con, consulta_id, gate.motivo or "sin_evidencia", f"capa {gate.capa}")

        top = recuperados[0]
        # Verificador de cita (design.md D4): el par documento/fragmento existe en el corpus cargado y su
        # estado es citable. Se comprueba antes de redactar para que un fragmento no verificado no llegue al
        # modelo ni a la respuesta.
        rechazo = self.indice.verificar_cita(top.fragmento.doc_id, top.fragmento.fragmento_id)
        if rechazo:
            self.db.agregar_paso(con, consulta_id, "verificar_cita", resultado=f"rechazada: {rechazo}")
            return self._abstencion(con, consulta_id, "cita_no_verificada", "verificador de cita")
        self.db.agregar_paso(con, consulta_id, "verificar_cita",
                             resultado=f"ok {top.fragmento.doc_id} {top.fragmento.fragmento_id}")
        frase = self.indice.frase_extractiva(mensaje, top)
        t = time.perf_counter()
        red = self.llm.redactar(mensaje, frase)
        paso_gen = self.db.agregar_paso(con, consulta_id, "generar", herramienta=None,
                                        resultado=f"{red.modelo} ({red.motivo})", ms=_ms(t))
        self.db.agregar_inferencia(con, consulta_id, paso_gen, proveedor=red.proveedor, modelo=red.modelo,
                                   latencia_ms=red.latencia_ms, fallback=red.fallback, motivo=red.motivo,
                                   error_codigo=red.error_codigo)

        # Filtro de salida (design.md D4): las referencias D\d{2} escritas por el modelo se eliminan; después,
        # ninguna cifra, mes, año ni título de otro documento que no esté en el fragmento citado.
        respuesta = re.sub(r"\s{2,}", " ", PATRON_CITA_MODELO.sub("", red.texto)).strip()
        ajenos = [d["titulo"] for d in self.indice.documentos if d["id"] != top.fragmento.doc_id]
        fuera = datos_no_soportados(respuesta, top.fragmento.cuerpo, ajenos)
        if fuera:
            # En la traza solo el tipo de dato rechazado, no el texto de la respuesta.
            tipos = ",".join(sorted({x.split(":", 1)[0] for x in fuera}))
            self.db.agregar_paso(con, consulta_id, "filtro_salida", resultado=f"no soportado por el fragmento: {tipos}")
            return self._abstencion(con, consulta_id, "dato_no_soportado", "filtro de salida")
        self.db.agregar_paso(con, consulta_id, "filtro_salida", resultado="ok")

        # La cita la adjunta el programa desde la recuperación.
        f = top.fragmento
        self.db.agregar_cita(con, consulta_id, f.doc_id, f.fragmento_id, f.titulo)
        self.db.agregar_paso(con, consulta_id, "citar", resultado=f"{f.doc_id} {f.fragmento_id}")
        cita = {"doc_id": f.doc_id, "titulo": f.titulo, "fragmento_id": f.fragmento_id, "texto": f.cuerpo}
        return self._base(respuesta=respuesta, citas=[cita], fuentes=self._fuentes(recuperados, f),
                          proveedor=red.proveedor, modelo=red.modelo, _estado="respondida")

    def _fuentes(self, recuperados, citado) -> list[dict]:
        """Panel «Fuentes del Instituto» (design.md D14): fragmentos recuperados con estado citable y score > 0,
        sin repetir; el citado va primero con citada=true. No es una cita: solo la cita es evidencia."""
        vistos, fuentes = set(), []
        candidatos = [citado] + [r.fragmento for r in recuperados
                                 if r.score > 0 and r.fragmento.estado not in self.cfg.estados_excluidos]
        for fr in candidatos:
            if fr.fragmento_id in vistos:
                continue
            vistos.add(fr.fragmento_id)
            fuentes.append({"doc_id": fr.doc_id, "titulo": fr.titulo, "fragmento_id": fr.fragmento_id,
                            "citada": fr.fragmento_id == citado.fragmento_id})
        return fuentes

    def _calcular(self, con, consulta_id: str, mensaje: str) -> dict:
        expr = tools.expresion_aritmetica(mensaje) or ""
        t = time.perf_counter()
        try:
            resultado = tools.calcular(expr)
            texto = f"Resultado: {resultado}"
        except (ValueError, SyntaxError, ZeroDivisionError) as e:
            texto = f"No se puede calcular: {e}"
        self.db.agregar_paso(con, consulta_id, "ejecutar", herramienta="calcular",
                             argumentos={"expresion": expr}, resultado=texto, ms=_ms(t))
        return self._base(respuesta=texto, modelo="reglas", _estado="respondida")

    def _proponer_correo(self, con, consulta_id: str, mensaje: str) -> dict:
        args = tools.propuesta_correo(mensaje)
        valido, razon = tools.validar_correo(args)
        if not valido:
            self.db.agregar_paso(con, consulta_id, "validar_herramienta", herramienta="redactar_correo",
                                 resultado=f"rechazada: {razon}")
            return self._base(respuesta=f"No puedo preparar el correo: {razon}.", modelo="reglas",
                              _estado="respondida")
        paso_id = self.db.agregar_paso(con, consulta_id, "proponer_accion", herramienta="redactar_correo",
                                       argumentos=args, resultado="pendiente de aprobación humana")
        aprobacion_id = self.db.crear_aprobacion(con, paso_id)
        self._pendientes[aprobacion_id] = args
        return self._base(
            respuesta="Preparé un BORRADOR de correo. No se ejecuta sin aprobación humana.",
            modelo="reglas", requiere_aprobacion=True, aprobacion_id=aprobacion_id,
            accion_propuesta={"herramienta": "redactar_correo", **args}, _estado="pendiente_aprobacion",
        )

    # --------------------------------------------------------------- /aprobar
    def aprobar(self, consulta_id: str, aprobacion_id: str, decision: str) -> dict:
        if decision not in ("aprobar", "denegar"):
            raise ErrorFlujo(422, "decision_invalida", "La decisión debe ser 'aprobar' o 'denegar'.", consulta_id)
        if self._expirar_si_vencida(consulta_id, aprobacion_id):
            raise ErrorFlujo(409, "solicitud_no_pendiente", "La solicitud expiró y no se ejecutó.", consulta_id)
        with self.db.conexion() as con:
            fila = self.db.obtener_aprobacion(con, consulta_id, aprobacion_id)
            if fila is None:
                raise ErrorFlujo(404, "solicitud_no_encontrada", "No existe esa solicitud de aprobación.", consulta_id)
            if fila["estado"] != "pendiente":
                raise ErrorFlujo(409, "solicitud_no_pendiente",
                                 f"La solicitud ya está {fila['estado']}.", consulta_id)

            args = self._pendientes[aprobacion_id]
            estado ="ejecutada" if decision == "aprobar" else "denegada"
            if not self.db.resolver_aprobacion(con, aprobacion_id, estado, decision):
                raise ErrorFlujo(409, "solicitud_no_pendiente", "La solicitud ya fue decidida.", consulta_id)
            self.db.agregar_paso(con, consulta_id, "aprobacion", herramienta="redactar_correo",
                                 resultado=f"decision={decision}")
            resultado = None
            if estado == "ejecutada":
                t = time.perf_counter()
                resultado = tools.redactar_correo(args["destinatario"], args["asunto"], args["cuerpo"])
                self.db.agregar_paso(con, consulta_id, "ejecutar", herramienta="redactar_correo",
                                     argumentos=args, resultado=resultado, ms=_ms(t))
            else:
                self.db.agregar_paso(con, consulta_id, "no_ejecutar", herramienta="redactar_correo",
                                     resultado="denegada: sin efecto")
            self.db.actualizar_estado_consulta(con, consulta_id, f"accion_{estado}")
            self._pendientes.pop(aprobacion_id, None)
        return {"consulta_id": consulta_id, "aprobacion_id": aprobacion_id, "estado": estado,
                "resultado": resultado, "traza_id": consulta_id}

    def _expirar_si_vencida(self, consulta_id: str, aprobacion_id: str) -> bool:
        """Marca como expirada (y confirma) una solicitud pendiente vencida o sin argumentos en memoria.

        Política por defecto: denegar. Una solicitud vencida, o perdida tras reiniciar el servidor,
        nunca se ejecuta.
        """
        with self.db.conexion() as con:
            fila = self.db.obtener_aprobacion(con, consulta_id, aprobacion_id)
            if fila is None or fila["estado"] != "pendiente":
                return False
            creada = datetime.fromisoformat(fila["creada_en"])
            vencida = datetime.now(timezone.utc) - creada > timedelta(minutes=self.cfg.aprobacion_ttl_min)
            if not vencida and aprobacion_id in self._pendientes:
                return False
            if self.db.resolver_aprobacion(con, aprobacion_id, "expirada", None):
                self.db.agregar_paso(con, consulta_id, "aprobacion", herramienta="redactar_correo",
                                     resultado="expirada: no se ejecuta")
                self.db.actualizar_estado_consulta(con, consulta_id, "accion_expirada")
        self._pendientes.pop(aprobacion_id, None)
        return True

    # ----------------------------------------------------------------- /trace
    def traza(self, consulta_id: str) -> dict:
        if not re.fullmatch(r"[0-9a-f]{32}", consulta_id or ""):
            raise ErrorFlujo(404, "traza_no_encontrada", "No existe esa traza.", consulta_id)
        datos = self.db.traza(consulta_id)
        if datos is None:
            raise ErrorFlujo(404, "traza_no_encontrada", "No existe esa traza.", consulta_id)
        for inf in datos["inferencias"]:
            inf["fallback"] = bool(inf["fallback"])
        return datos
