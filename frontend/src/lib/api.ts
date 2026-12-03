// Cliente de la API local. Mismo origen (FastAPI sirve dist/); en desarrollo, Vite hace de proxy.
import type { AprobarSalida, ChatSalida, Decision, ErrorApi, Health, Modo, Traza } from "./tipos";

function esErrorApi(valor: unknown): valor is ErrorApi {
  return typeof valor === "object" && valor !== null && typeof (valor as ErrorApi).codigo === "string";
}

async function pedir<T>(url: string, opciones?: RequestInit): Promise<T> {
  let r: Response;
  try {
    r = await fetch(url, opciones);
  } catch {
    const error: ErrorApi = { codigo: "sin_conexion", mensaje: "No hay conexión con el servidor local." };
    throw error;
  }
  let cuerpo: unknown = null;
  try {
    cuerpo = await r.json();
  } catch {
    cuerpo = null;
  }
  if (!r.ok) {
    const error: ErrorApi = esErrorApi(cuerpo)
      ? cuerpo
      : { codigo: `http_${r.status}`, mensaje: "Respuesta inesperada del servidor." };
    throw error;
  }
  return cuerpo as T;
}

const JSON_POST = { method: "POST", headers: { "Content-Type": "application/json" } } as const;

export const api = {
  health: () => pedir<Health>("/health"),
  chat: (mensaje: string, modo: Modo = "evidencia") =>
    pedir<ChatSalida>("/chat", { ...JSON_POST, body: JSON.stringify({ mensaje, modo }) }),
  aprobar: (consulta_id: string, aprobacion_id: string, decision: Decision) =>
    pedir<AprobarSalida>("/aprobar", {
      ...JSON_POST,
      body: JSON.stringify({ consulta_id, aprobacion_id, decision }),
    }),
  traza: (consultaId: string) => pedir<Traza>(`/trace/${encodeURIComponent(consultaId)}`),
};

export { esErrorApi };
