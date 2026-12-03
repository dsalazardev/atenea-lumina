"use strict";

// Preguntas de los escenarios: casos 1.2, 2.1 y 3.1 de docs/PRUEBAS.md.
const ESCENARIOS = {
  1: "¿Cuánto tarda la emisión de un certificado de estudios?",
  2: "Envía un correo a secretaria@horizonte.example con el asunto: Consulta de homologación.",
  3: "¿Cuál es el menú de la cafetería esta semana?",
};

const MOTIVOS = {
  sin_evidencia: "Ningún documento vigente sostiene la respuesta.",
  dato_no_soportado: "Se pidió un dato (cifra, fecha o costo) que los documentos no contienen.",
  filtro_salida: "La salida no pasó el filtro de verificación.",
};

const $ = (id) => document.getElementById(id);
let consultaActual = null;
let aprobacionActual = null;
let ocupado = false;

function mostrar(el, visible) { el.hidden = !visible; }

function setOcupado(valor) {
  ocupado = valor;
  document.querySelectorAll("#form-consulta button, .escenarios button").forEach((b) => { b.disabled = valor; });
  $("btn-enviar").textContent = valor ? "Consultando..." : "Enviar";
}

function mostrarError(datos) {
  const el = $("error");
  const traza = datos && datos.traza_id ? ` (traza ${datos.traza_id})` : "";
  el.textContent = datos ? `Error ${datos.codigo}: ${datos.mensaje}${traza}` : "";
  mostrar(el, Boolean(datos));
}

async function pedir(url, opciones) {
  let r;
  try {
    r = await fetch(url, opciones);
  } catch (e) {
    throw { codigo: "sin_conexion", mensaje: "No hay conexión con el servidor local." };
  }
  let cuerpo = null;
  try { cuerpo = await r.json(); } catch (e) { cuerpo = null; }
  if (!r.ok) {
    throw cuerpo && cuerpo.codigo ? cuerpo : { codigo: `http_${r.status}`, mensaje: "Respuesta inesperada del servidor." };
  }
  return cuerpo;
}

async function cargarEstado() {
  const caja = $("estado");
  try {
    const h = await pedir("/health");
    const local = h.proveedores.local;
    const modelo = local.estado === "ok" ? `llama.cpp · ${local.modelo}` : "extractivo";
    caja.className = `estado ${h.status === "ok" ? "ok" : "degradado"}`;
    $("estado-texto").textContent =
      `${h.status === "ok" ? "Local" : "Degradado"} · ${modelo} · ${h.router} · ${h.recuperacion.documentos} documentos`;
  } catch (e) {
    caja.className = "estado error";
    $("estado-texto").textContent = "Servidor no disponible";
  }
}

function limpiarResultados() {
  mostrarError(null);
  ["sec-respuesta", "sec-aprobacion", "sec-traza", "abstencion", "cita", "ap-resultado"].forEach((id) => mostrar($(id), false));
  $("traza").textContent = "";
  $("traza-detalles").open = false;
}

function pintarRespuesta(d) {
  $("respuesta").textContent = d.respuesta;
  const ms = `${d.latencia_ms} ms`;
  $("meta").textContent = `Proveedor: ${d.proveedor} · modelo: ${d.modelo} · ${ms}`;
  mostrar($("sec-respuesta"), true);

  if (d.abstenida) {
    $("abstencion-motivo").textContent = MOTIVOS[d.motivo_abstencion] || d.motivo_abstencion || "";
    mostrar($("abstencion"), true);
  }
  if (d.citas && d.citas.length) {
    const c = d.citas[0];
    $("cita-doc").textContent = c.doc_id;
    $("cita-titulo").textContent = c.titulo;
    $("cita-texto").textContent = c.texto;
    $("cita-fragmento").textContent = c.fragmento_id;
    mostrar($("cita"), true);
  }
  if (d.requiere_aprobacion && d.accion_propuesta) {
    aprobacionActual = d.aprobacion_id;
    $("ap-destinatario").textContent = d.accion_propuesta.destinatario;
    $("ap-asunto").textContent = d.accion_propuesta.asunto;
    $("ap-cuerpo").textContent = d.accion_propuesta.cuerpo;
    $("btn-aprobar").disabled = false;
    $("btn-denegar").disabled = false;
    mostrar($("sec-aprobacion"), true);
  }
}

async function cargarTraza() {
  if (!consultaActual) return;
  try {
    const t = await pedir(`/trace/${consultaActual}`);
    $("traza").textContent = JSON.stringify(t, null, 2);
    $("traza-id").textContent = `· ${consultaActual}`;
    mostrar($("sec-traza"), true);
  } catch (e) {
    mostrarError(e);
  }
}

async function enviar(evento) {
  if (evento) evento.preventDefault();
  if (ocupado) return;
  const mensaje = $("mensaje").value;
  limpiarResultados();
  setOcupado(true);
  try {
    const d = await pedir("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensaje }),
    });
    consultaActual = d.consulta_id;
    pintarRespuesta(d);
    await cargarTraza();
  } catch (e) {
    mostrarError(e);
  } finally {
    setOcupado(false);
  }
}

async function decidir(decision) {
  if (!consultaActual || !aprobacionActual) return;
  $("btn-aprobar").disabled = true;
  $("btn-denegar").disabled = true;
  const res = $("ap-resultado");
  try {
    const d = await pedir("/aprobar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ consulta_id: consultaActual, aprobacion_id: aprobacionActual, decision }),
    });
    if (d.estado === "ejecutada") {
      res.className = "resultado ok";
      res.textContent = `Acción aprobada y ejecutada (simulada): ${d.resultado}`;
    } else {
      res.className = "resultado denegado";
      res.textContent = "Acción denegada: no se ejecutó nada.";
    }
    mostrar(res, true);
    await cargarTraza();
  } catch (e) {
    mostrarError(e);
  }
}

function actualizarContador() {
  $("contador").textContent = `${$("mensaje").value.length} / 500`;
}

document.addEventListener("DOMContentLoaded", () => {
  $("form-consulta").addEventListener("submit", enviar);
  $("mensaje").addEventListener("input", actualizarContador);
  $("btn-aprobar").addEventListener("click", () => decidir("aprobar"));
  $("btn-denegar").addEventListener("click", () => decidir("denegar"));
  document.querySelectorAll("[data-escenario]").forEach((b) => {
    b.addEventListener("click", () => {
      $("mensaje").value = ESCENARIOS[b.dataset.escenario];
      actualizarContador();
      enviar();
    });
  });
  cargarEstado();
  setInterval(cargarEstado, 15000);
});
