// Comportamiento de la app de chat: burbujas por turno, fuentes, traza por mensaje, hoja de aprobación, carga,
// foco y View Transitions. Toda decisión de negocio (cita, abstención, aprobación, fuentes, modo) la toma
// FastAPI; aquí solo se pinta, siempre con textContent.
import { api, esErrorApi } from "./api";
import type { ChatSalida, Decision, ErrorApi, Fuente, Modo } from "./tipos";

// Preguntas de los escenarios: casos 1.2, 2.1 y 3.1 de docs/PRUEBAS.md.
const ESCENARIOS: Record<string, string> = {
  "1": "¿Cuánto tarda la emisión de un certificado de estudios?",
  "2": "Envía un correo a secretaria@horizonte.example con el asunto: Consulta de homologación.",
  "3": "¿Cuál es el menú de la cafetería esta semana?",
};

const MOTIVOS: Record<string, string> = {
  sin_evidencia: "Ningún documento vigente sostiene la respuesta.",
  dato_no_soportado: "Se pidió un dato (cifra, fecha o costo) que los documentos no contienen.",
  cita_no_verificada: "La cita no se pudo verificar contra los documentos del Instituto; por eso no se muestra la respuesta.",
  filtro_salida: "La salida no pasó el filtro de verificación.",
  sin_busqueda_web: "ATENEA no tiene acceso a internet.",
  tema_institucional: "En modo Abierto no se dan datos del Instituto.",
};

const AVISO_MODO: Record<Modo, string> = {
  auto: "Auto: documentos con cita o respuesta general sin evidencia",
  evidencia: "Evidencia: solo documentos del Instituto, con cita o abstención",
  abierto: "Abierto: solo respuestas generales, sin datos del Instituto",
};

const NOMBRE_MODO: Record<Modo, string> = { auto: "Auto", evidencia: "Evidencia", abierto: "Abierto" };

const CARGANDO: Record<Modo, string> = {
  auto: "Pensando...",
  evidencia: "Consultando los documentos locales...",
  abierto: "Preparando una respuesta general...",
};

// Nombre legible del proveedor. Nunca la URL ni datos de configuración del remoto.
function nombreProveedor(proveedor: string): string {
  return proveedor === "remoto" ? "DeepSeek (remoto)" : proveedor === "local" ? "Local" : proveedor === "reglas" ? "Reglas" : proveedor;
}

// Modo que informó el backend. Un backend anterior a la entrada universal no envía el campo: se dice tal cual,
// sin suponer el modo pedido.
function etiquetaModo(modo: unknown): string {
  return modo === "auto" || modo === "evidencia" || modo === "abierto" ? `Modo ${NOMBRE_MODO[modo]}` : "Modo no informado";
}

// Motivo real cuando una respuesta general no salió o vino de un segundo proveedor.
function textoMotivo(d: ChatSalida): string {
  const m = d.motivo_proveedor ?? "";
  const senal = m.includes(":") ? m.split(":")[1] : "";
  switch (d.desenlace) {
    case "local_rechazado":
      return `El modelo local respondió, pero no pasó el filtro (señal: ${senal}).`;
    case "remoto_rechazado":
      return `DeepSeek respondió, pero no pasó el filtro (señal: ${senal}).`;
    case "remoto_error":
      return `DeepSeek no respondió (${m}).`;
    case "no_disponible":
      return "Ningún modelo estaba disponible.";
    case "remoto_ok":
      return d.fallback ? "El modelo local no dio una respuesta válida; respondió DeepSeek." :
        m === "presupuesto_excedido" ? "La pregunta superó el presupuesto del modelo local; respondió DeepSeek." : "";
    default:
      return "";
  }
}

const MAX = 500;
const INTERVALO_ESTADO_MS = 15000;
const ALTO_MAX_TEXTO_PX = 140;

function $<T extends HTMLElement = HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Falta el elemento #${id}`);
  return el as T;
}

function parte<T extends HTMLElement = HTMLElement>(raiz: ParentNode, nombre: string): T {
  const el = raiz.querySelector<T>(`[data-parte="${nombre}"]`);
  if (!el) throw new Error(`Falta la parte ${nombre}`);
  return el;
}

let consultaAprobacion: string | null = null;
let aprobacionActual: string | null = null;
let turnoAprobacion: HTMLElement | null = null;
let ocupado = false;

function mostrar(el: HTMLElement, visible: boolean): void {
  el.hidden = !visible;
}

// --- View Transitions ---------------------------------------------------------------------------------------
// Animan la entrada de burbujas, la salida del estado vacío y el cambio de modo. Sin soporte del navegador o con
// «reducir movimiento», el cambio se aplica directamente. La API es nativa: no hay dependencias.
interface TransicionVista {
  finished: Promise<void>;
  updateCallbackDone: Promise<void>;
}
type DocumentoConTransiciones = Document & { startViewTransition?: (cambio: () => void) => TransicionVista };

const reducirMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)");

async function transicion(cambio: () => void, nuevos: HTMLElement[] = []): Promise<void> {
  const doc = document as DocumentoConTransiciones;
  if (typeof doc.startViewTransition !== "function" || reducirMovimiento.matches || document.hidden) {
    cambio();
    return;
  }
  // Cada elemento nuevo recibe un nombre único solo durante la transición (los nombres no pueden repetirse).
  const vt = doc.startViewTransition(() => {
    cambio();
    nuevos.forEach((el, i) => el.classList.add(`vt-nueva-${i}`));
  });
  try {
    await vt.updateCallbackDone;
  } catch {
    // Si la transición se omite, el cambio ya se aplicó o se aplica sin animación.
  }
  void vt.finished.catch(() => undefined).finally(() => {
    nuevos.forEach((el, i) => el.classList.remove(`vt-nueva-${i}`));
  });
}

// --- Modo ---------------------------------------------------------------------------------------------------
function radiosModo(): HTMLInputElement[] {
  return Array.from(document.querySelectorAll<HTMLInputElement>('input[name="modo"]'));
}

function modoActual(): Modo {
  const valor = radiosModo().find((r) => r.checked)?.value;
  return valor === "evidencia" || valor === "abierto" ? valor : "auto";
}

function fijarModo(modo: Modo): void {
  radiosModo().forEach((r) => (r.checked = r.value === modo));
  pintarModo();
}

function pintarModo(): void {
  const modo = modoActual();
  const aviso = $("modo-aviso");
  aviso.textContent = AVISO_MODO[modo];
  aviso.className = `modo-aviso ${modo}`;
  $("cab-modo").textContent = `Modo ${NOMBRE_MODO[modo]}`;
}

// --- Estado de la página ------------------------------------------------------------------------------------
function setOcupado(valor: boolean): void {
  ocupado = valor;
  document
    .querySelectorAll<HTMLButtonElement>("#form-consulta button, [data-escenario], [data-sugerencia], #btn-limpiar")
    .forEach((b) => (b.disabled = valor));
  radiosModo().forEach((r) => (r.disabled = valor));
  $("btn-enviar").setAttribute("aria-label", valor ? "Enviando, espera la respuesta" : "Enviar");
  $("sec-consulta").setAttribute("aria-busy", String(valor));
  $("sec-conversacion").setAttribute("aria-busy", String(valor));
  $("cargando-texto").textContent = CARGANDO[modoActual()];
  mostrar($("cargando"), valor);
}

function mostrarError(datos: ErrorApi | null): void {
  const el = $("error");
  const traza = datos?.traza_id ? ` (traza ${datos.traza_id})` : "";
  el.textContent = datos ? `Error ${datos.codigo}: ${datos.mensaje}${traza}` : "";
  mostrar(el, Boolean(datos));
}

function comoError(e: unknown): ErrorApi {
  return esErrorApi(e) ? e : { codigo: "error_cliente", mensaje: "Error inesperado en la página." };
}

async function cargarEstado(): Promise<void> {
  const caja = $("estado");
  try {
    const h = await api.health();
    const local = h.proveedores.local;
    const qwen = local.estado === "ok" && /qwen/i.test(local.modelo);
    const modelo = local.estado === "ok" ? (qwen ? "Qwen" : local.modelo) : "extractivo";
    caja.className = `estado ${h.status === "ok" ? "ok" : "degradado"}`;
    $("estado-texto").textContent = h.status === "ok" ? `Local · ${modelo}` : `Degradado · ${modelo}`;
    caja.title = `Router: ${h.router}`;
    // La cifra viene de /health (recuperacion.documentos), no se escribe a mano.
    const n = h.recuperacion.documentos;
    $("corpus").textContent = `${n} documentos locales`;
    document.querySelectorAll<HTMLElement>("[data-corpus-documentos]").forEach((el) => {
      el.textContent = `los ${n} documentos`;
    });
  } catch {
    caja.className = "estado error";
    $("estado-texto").textContent = "Servidor no disponible";
    $("corpus").textContent = "documentos locales sin conexión";
  }
}

function hora(): string {
  return new Date().toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" });
}

// --- Pintado de una respuesta -------------------------------------------------------------------------------
function pintarFuentes(raiz: HTMLElement, fuentes: Fuente[]): void {
  const lista = parte<HTMLUListElement>(raiz, "fuentes-lista");
  lista.replaceChildren();
  for (const f of fuentes) {
    const li = document.createElement("li");
    li.className = f.citada ? "fuente citada" : "fuente";
    const doc = document.createElement("span");
    doc.className = "insignia";
    doc.textContent = f.doc_id;
    const titulo = document.createElement("span");
    titulo.className = "fuente-titulo";
    titulo.textContent = f.titulo;
    const detalle = document.createElement("span");
    detalle.className = "fuente-detalle";
    detalle.textContent = `${f.fragmento_id} · ${f.citada ? "citada" : "consultada"}`;
    li.append(doc, " ", titulo, " ", detalle);
    lista.append(li);
  }
  // El adjunto solo aparece si hay fuentes del Instituto.
  mostrar(parte(raiz, "fuentes"), fuentes.length > 0);
}

function pintarRespuesta(turno: HTMLElement, d: ChatSalida): void {
  parte(turno, "respuesta").textContent = d.respuesta;
  parte(turno, "meta").textContent =
    `${nombreProveedor(d.proveedor)} · ${d.modelo} · ${d.latencia_ms} ms · ${etiquetaModo(d.modo)} · ${hora()}`;
  const motivo = textoMotivo(d);
  parte(turno, "motivo").textContent = motivo;
  mostrar(parte(turno, "motivo"), motivo !== "");
  parte(turno, "traza-id").textContent = d.traza_id;
  turno.dataset.trazaId = d.traza_id;
  // «Sin evidencia documental» solo cuando un modelo dio una respuesta general válida.
  const general = d.sin_evidencia && (d.desenlace === "local_ok" || d.desenlace === "remoto_ok");
  mostrar(parte(turno, "sin-evidencia"), general);
  parte(turno, "sin-evidencia-etiqueta").textContent = `${nombreProveedor(d.proveedor)} · sin evidencia documental`;

  if (d.abstenida) {
    const motivoAbs = d.motivo_abstencion ?? "";
    parte(turno, "abstencion-motivo").textContent = MOTIVOS[motivoAbs] ?? motivoAbs;
    mostrar(parte(turno, "abstencion"), true);
  }
  const cita = d.citas[0];
  // Una respuesta sin evidencia nunca muestra la tarjeta de cita.
  if (cita && !d.sin_evidencia) {
    parte(turno, "cita-doc").textContent = cita.doc_id;
    parte(turno, "cita-titulo").textContent = cita.titulo;
    parte(turno, "cita-texto").textContent = cita.texto;
    parte(turno, "cita-fragmento").textContent = cita.fragmento_id;
    mostrar(parte(turno, "cita"), true);
  }
  pintarFuentes(turno, d.fuentes ?? []);

  if (d.requiere_aprobacion && d.accion_propuesta) {
    consultaAprobacion = d.consulta_id;
    aprobacionActual = d.aprobacion_id;
    turnoAprobacion = turno;
    $("ap-destinatario").textContent = d.accion_propuesta.destinatario;
    $("ap-asunto").textContent = d.accion_propuesta.asunto;
    $("ap-cuerpo").textContent = d.accion_propuesta.cuerpo;
    $<HTMLButtonElement>("btn-aprobar").disabled = false;
    $<HTMLButtonElement>("btn-denegar").disabled = false;
    mostrar($("btn-aprobar"), true);
    mostrar($("btn-denegar"), true);
    mostrar($("btn-cerrar-aprobacion"), false);
    mostrar($("ap-resultado"), false);
    mostrar(parte(turno, "accion"), true);
  }
}

async function cargarTraza(turno: HTMLElement): Promise<void> {
  const id = turno.dataset.trazaId;
  if (!id) return;
  const pre = parte(turno, "traza");
  try {
    const t = await api.traza(id);
    pre.textContent = JSON.stringify(t, null, 2);
  } catch (e) {
    const err = comoError(e);
    pre.textContent = `No se pudo cargar la traza: ${err.codigo}`;
  }
}

function nuevoTurno(pregunta: string): HTMLElement {
  const tpl = $<HTMLTemplateElement>("tpl-turno");
  const fragmento = tpl.content.cloneNode(true) as DocumentFragment;
  const turno = fragmento.querySelector<HTMLElement>(".turno");
  if (!turno) throw new Error("Plantilla de turno incompleta");
  parte(turno, "pregunta").textContent = pregunta;
  parte(turno, "hora-usuario").textContent = hora();
  const detalles = parte<HTMLDetailsElement>(turno, "traza-detalles");
  // La traza de cada mensaje se pide al abrirla, y se refresca cada vez.
  detalles.addEventListener("toggle", () => {
    if (detalles.open) void cargarTraza(turno);
  });
  parte(turno, "abrir-aprobacion").addEventListener("click", () => abrirAprobacion());
  return turno;
}

// Desplaza el hilo hasta la burbuja: al final si cabe entera; si es más alta que el hilo, a su comienzo.
function llevarA(el: HTMLElement): void {
  const hilo = $("sec-conversacion");
  el.scrollIntoView({ block: el.offsetHeight > hilo.clientHeight ? "start" : "end" });
}

// --- Envío --------------------------------------------------------------------------------------------------
async function enviar(evento?: Event): Promise<void> {
  evento?.preventDefault();
  if (ocupado) return;
  // Se marca ocupado ya: la transición aplica el cambio en un fotograma posterior y no debe colarse otro envío.
  ocupado = true;
  const caja = $<HTMLTextAreaElement>("mensaje");
  const mensaje = caja.value;
  mostrarError(null);
  // La burbuja del usuario aparece al enviar; la de ATENEA, al llegar la respuesta.
  const turno = nuevoTurno(mensaje);
  const burbujaUsuario = turno.querySelector<HTMLElement>(".fila-usuario");
  await transicion(() => {
    mostrar($("vacio"), false);
    $("mensajes").append(turno);
    caja.value = "";
    ajustarTexto();
    setOcupado(true);
  }, burbujaUsuario ? [burbujaUsuario] : []);
  llevarA($("cargando"));
  try {
    const d = await api.chat(mensaje, modoActual());
    const fila = parte(turno, "fila-atenea");
    await transicion(() => {
      pintarRespuesta(turno, d);
      mostrar(fila, true);
      setOcupado(false);
    }, [fila]);
    // Foco a la respuesta: el lector de pantalla la anuncia y el teclado sigue desde ahí.
    const burbuja = parte(turno, "titulo");
    burbuja.focus({ preventScroll: true });
    llevarA(burbuja);
    if (d.requiere_aprobacion && d.accion_propuesta) abrirAprobacion();
  } catch (e) {
    // Sin respuesta: se retira la burbuja y el texto vuelve al compositor para reintentar.
    turno.remove();
    if ($("mensajes").children.length === 0) mostrar($("vacio"), true);
    caja.value = mensaje;
    ajustarTexto();
    setOcupado(false);
    mostrarError(comoError(e));
    caja.focus();
  }
}

// --- Aprobación (hoja modal) --------------------------------------------------------------------------------
function abrirAprobacion(): void {
  const hoja = $<HTMLDialogElement>("sec-aprobacion");
  if (!hoja.open) hoja.showModal();
  $("t-aprobacion").focus();
}

function cerrarAprobacion(): void {
  const hoja = $<HTMLDialogElement>("sec-aprobacion");
  if (hoja.open) hoja.close();
}

async function decidir(decision: Decision): Promise<void> {
  if (!consultaAprobacion || !aprobacionActual) return;
  $<HTMLButtonElement>("btn-aprobar").disabled = true;
  $<HTMLButtonElement>("btn-denegar").disabled = true;
  const res = $("ap-resultado");
  try {
    const d = await api.aprobar(consultaAprobacion, aprobacionActual, decision);
    const ejecutada = d.estado === "ejecutada";
    res.className = ejecutada ? "resultado ok" : "resultado denegado";
    res.textContent = ejecutada
      ? `Acción aprobada y ejecutada (simulada): ${d.resultado ?? ""}`
      : "Acción denegada: no se ejecutó nada.";
    mostrar(res, true);
    mostrar($("btn-aprobar"), false);
    mostrar($("btn-denegar"), false);
    mostrar($("btn-cerrar-aprobacion"), true);
    res.focus();
    if (turnoAprobacion) {
      const estado = parte(turnoAprobacion, "accion-estado");
      estado.textContent = ejecutada ? "Correo aprobado y ejecutado (simulado)." : "Correo denegado: no se ejecutó nada.";
      estado.className = ejecutada ? "accion-estado ok" : "accion-estado denegado";
      mostrar(parte(turnoAprobacion, "abrir-aprobacion"), false);
      if (parte<HTMLDetailsElement>(turnoAprobacion, "traza-detalles").open) await cargarTraza(turnoAprobacion);
    }
    consultaAprobacion = null;
    aprobacionActual = null;
  } catch (e) {
    $<HTMLButtonElement>("btn-aprobar").disabled = false;
    $<HTMLButtonElement>("btn-denegar").disabled = false;
    res.className = "resultado denegado";
    const err = comoError(e);
    res.textContent = `Error ${err.codigo}: ${err.mensaje}`;
    mostrar(res, true);
    res.focus();
  }
}

// --- Compositor ---------------------------------------------------------------------------------------------
function ajustarTexto(): void {
  const caja = $<HTMLTextAreaElement>("mensaje");
  $("contador").textContent = `${caja.value.length}/${MAX}`;
  caja.style.height = "auto";
  caja.style.height = `${Math.min(caja.scrollHeight, ALTO_MAX_TEXTO_PX)}px`;
}

function enviarEnModo(pregunta: string, modo: Modo): void {
  // Las sugerencias se envían en Auto; los escenarios del Demo Day, en Evidencia.
  if (ocupado) return;
  fijarModo(modo);
  $<HTMLTextAreaElement>("mensaje").value = pregunta;
  ajustarTexto();
  void enviar();
}

// Nueva conversación: solo limpia la vista. No borra trazas ni cambia nada en el servidor.
function limpiar(): void {
  if (ocupado) return;
  cerrarAprobacion();
  void transicion(() => {
    $("mensajes").replaceChildren();
    mostrar($("vacio"), true);
    mostrarError(null);
  });
  consultaAprobacion = null;
  aprobacionActual = null;
  turnoAprobacion = null;
  $("sec-conversacion").scrollTop = 0;
  $("mensaje").focus();
}

function iniciar(): void {
  $("form-consulta").addEventListener("submit", (e) => void enviar(e));
  $("mensaje").addEventListener("input", ajustarTexto);
  $("mensaje").addEventListener("keydown", (e) => {
    // Ctrl+Enter envía desde el área de texto; Enter solo sigue escribiendo.
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) void enviar(e);
  });
  $("btn-aprobar").addEventListener("click", () => void decidir("aprobar"));
  $("btn-denegar").addEventListener("click", () => void decidir("denegar"));
  $("btn-cerrar-aprobacion").addEventListener("click", cerrarAprobacion);
  $("sec-aprobacion").addEventListener("close", () => {
    // Al cerrar la hoja, el foco vuelve a la burbuja de la acción.
    if (turnoAprobacion) parte(turnoAprobacion, "titulo").focus();
  });
  $("btn-limpiar").addEventListener("click", limpiar);
  fijarModo("auto"); // Auto por defecto, también si el navegador restaura el formulario
  radiosModo().forEach((r) => r.addEventListener("change", () => void transicion(pintarModo)));
  document.querySelectorAll<HTMLButtonElement>("[data-escenario]").forEach((b) => {
    b.addEventListener("click", () => {
      const pregunta = ESCENARIOS[b.dataset.escenario ?? ""];
      if (pregunta) enviarEnModo(pregunta, "evidencia");
    });
  });
  document.querySelectorAll<HTMLButtonElement>("[data-sugerencia]").forEach((b) => {
    b.addEventListener("click", () => {
      const pregunta = b.dataset.sugerencia;
      if (pregunta) enviarEnModo(pregunta, "auto");
    });
  });
  ajustarTexto();
  void cargarEstado();
  window.setInterval(() => void cargarEstado(), INTERVALO_ESTADO_MS);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", iniciar);
} else {
  iniciar();
}
