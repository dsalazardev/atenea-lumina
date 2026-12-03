// Contratos de la API de FastAPI (backend/app/schemas.py, backend/app/main.py y backend/app/db.py).
// Solo reflejan lo que el backend devuelve: no añaden ni renombran campos.

export interface Cita {
  doc_id: string;
  titulo: string;
  fragmento_id: string;
  texto: string;
}

// Entrada del panel «Fuentes del Instituto» (backend/app/schemas.py, Fuente). No es una cita.
export interface Fuente {
  doc_id: string;
  titulo: string;
  fragmento_id: string;
  citada: boolean;
}

export interface AccionPropuesta {
  herramienta: string;
  destinatario: string;
  asunto: string;
  cuerpo: string;
}

// La interfaz envía "auto" por defecto; la API, sin campo modo, usa "evidencia".
export type Modo = "auto" | "evidencia" | "abierto";

export type Intencion =
  | "saludo"
  | "capacidades"
  | "agradecimiento"
  | "despedida"
  | "conversacion"
  | "consulta_documental"
  | "calculo"
  | "redactar_correo"
  | "abierto"
  | "sugerencias"
  | "aclaracion"
  | "limite";

export interface ChatSalida {
  consulta_id: string;
  traza_id: string;
  respuesta: string;
  abstenida: boolean;
  motivo_abstencion: string | null;
  citas: Cita[];
  // Obligatorio: [] sin evidencia, en abstención, en modo abierto y en reglas.
  fuentes: Fuente[];
  proveedor: string;
  modelo: string;
  requiere_aprobacion: boolean;
  aprobacion_id: string | null;
  latencia_ms: number;
  accion_propuesta?: AccionPropuesta | null;
  intencion: Intencion;
  // true solo en una respuesta general (auto o abierto): no se basa en los documentos y no lleva cita.
  sin_evidencia: boolean;
  // Un backend anterior a la entrada universal no envía el campo: la interfaz muestra «Modo no informado».
  modo?: Modo;
  // Motivo del proveedor: presupuesto, local_rechazado:<señal>, remoto_error, remoto_timeout...
  motivo_proveedor: string | null;
  // reglas | rag_cita | abstencion | limite | local_ok | remoto_ok | local_rechazado | remoto_rechazado |
  // remoto_error | local_error | no_disponible
  desenlace: string;
  fallback: boolean;
}

export type Decision = "aprobar" | "denegar";

export interface AprobarSalida {
  consulta_id: string;
  aprobacion_id: string;
  estado: string; // "ejecutada" | "denegada"
  resultado: string | null;
  traza_id: string;
}

export interface ErrorApi {
  codigo: string;
  mensaje: string;
  traza_id?: string | null;
}

export interface ProveedorLocal {
  estado: "ok" | "no_disponible" | "deshabilitado";
  modelo: string;
  latencia_ms: number | null;
}

// /health nunca devuelve la clave, la URL ni la sesión del remoto.
export interface ProveedorRemoto {
  estado: "ok" | "no_configurado" | "deshabilitado" | "error";
  configurado: boolean;
  habilitado: boolean;
  modelo: string | null;
  ultimo_error: string | null;
}

export interface Health {
  status: "ok" | "degradado";
  router: string;
  proveedores: { local: ProveedorLocal; remoto: ProveedorRemoto };
  recuperacion: { metodo: string; documentos: number; fragmentos: number; top_k: number };
  gate: { score_norm_min: number; cobertura_min: number; capas: string[] };
  sqlite: string;
  frontend?: "dist" | "legacy";
  version: string;
  hora: string;
}

// La traza se muestra tal cual (JSON): el frontend no interpreta su estructura.
export type Traza = Record<string, unknown>;
