# Arquitectura · ATENEA Lumina

**Versión:** 1.3 · 3 de diciembre de 2026.
**Qué cambió en la v1.3:** se aplica el change OpenSpec `atenea-producto-confiable`:
- §5.1 documenta el contrato implementado de `POST /chat`, con `modo` (`evidencia` o `abierto`) y `fuentes[]` obligatorio;
- §7 recoge los umbrales reales del gate;
- §8.1 añade `ATENEA_LOCAL_PRESUPUESTO_TOKENS` y `ATENEA_SENAL_REPETICION_MIN`, medidos;
- ADR-09 queda enmendado por ADR-16 y ADR-11 por ADR-14, y se añaden ADR-13 a ADR-16;
- §9.1 lista los desfases que siguen abiertos.

Cada cifra nueva cita su archivo de `docs/evidencias/`.
**Qué cambió en la v1.2:** incorpora la medición real de llama.cpp en este Ryzen (45,46 tok/s, 0,327 s de TTFT, 670,5 MB de RSS) y sustituye las estimaciones de ADR-02 y §10; añade la fuente S17 y alinea IDEA.md con el M08.
**Alcance:** arquitectura lógica, contratos, datos, inferencia híbrida y presupuesto para el Demo Day del 3 de diciembre de 2026.
**Fuentes locales:** `B\IDEA.md`; `B\docs\EXPLORACION.md`; `B\docs\VIABILIDAD.md`; `A\Módulo 08...\El desafío final Demo Day.md`; `A\Módulo 08...\Presenta lo que has construido.md`; `A\Módulo 06...\Entrega_Mision_06\`; `A\Módulo 05...\Entrega_Mision_05\`; CSV de M03, M04, M05 y M06.
**Convención de rutas:** `A\Módulo NN...` abrevia la carpeta del módulo; el resto de la ruta (subcarpeta y archivo) es exacto. Para M08, la carpeta completa es `A\Módulo 08 - Demo Day IA hecha en Caldas\01 - Contenido académico\Texto (Markdown)`.
**Fuentes web:** identificadas como `[S1]` a `[S17]` en la sección 13. Cada dato técnico nuevo lleva su marcador.
**Restricción de hardware:** portátil Windows 11, 16 GB de RAM, Ryzen 5 Pro, iGPU AMD de 2 GB. Inferencia en CPU. El diseño debe dejar al menos 4 GB libres para el sistema, el backend y el navegador.
**Regla:** las cifras medidas llevan archivo o URL; las estimadas se marcan con el cálculo a la vista.

---

## 1. Resumen

1. ATENEA Lumina es un asistente local de orientación académica sobre 12 documentos ficticios del Instituto Universitario Horizonte.
2. Responde con el fragmento recuperado y la cita del documento; no responde de memoria.
3. Se abstiene cuando ningún fragmento sostiene la respuesta, mediante un gate determinista y un verificador de afirmaciones.
4. Usa tres herramientas: consultar documentos, calcular y redactar un borrador de correo.
5. Las acciones sensibles se detienen y requieren aprobación humana; la política por defecto es denegar.
6. Registra una traza por consulta: recuperación, proveedor, modelo, pasos, citas, aprobaciones y latencia, en SQLite.
7. Por defecto corre en CPU con Qwen2.5-0.5B-Instruct Q8_0 mediante llama.cpp; opcionalmente puede usar DeepSeek V4.1 Flash 1017 en OpenCode Go, compatible con OpenAI.
8. El Demo Day muestra tres escenarios: consulta resuelta, acción con aprobación y solicitud fuera de alcance, con el perfil **local-only**.
9. El proveedor remoto es una opción de desarrollo y evaluación; no es una dependencia del Demo Day.
10. No incluye Angular, PWA, autenticación, despliegue en nube, voz, WhatsApp ni datos reales.

---

## 2. Vista C4 de contexto

**Texto.** El actor es el estudiante o aspirante del Instituto. Usa un navegador en el mismo portátil. El sistema es ATENEA Lumina. Por defecto corre completo en local: no llama a una API de terceros, no usa autenticación y no depende de internet durante la demostración. Los datos son los 12 documentos ficticios D01-D12, guardados como archivos locales. El aula virtual queda fuera del runtime: solo se usa para subir el video, la ficha y el enlace técnico. La iGPU no participa.

El proveedor remoto es **opcional**: se usa solo si `ATENEA_REMOTE_ENABLED=true`, hay red, hay clave y la regla de privacidad lo permite `[S1]`. En el perfil Demo Day está desactivado. La notación es C4 simplificada en `flowchart` para asegurar el render en cualquier visor Mermaid; los actores, el sistema y las fronteras son los de C4.

```mermaid
flowchart LR
  U["Estudiante o aspirante<br/>consulta trámites"] --> UI["Navegador del portátil<br/>interfaz local"]
  UI --> S["ATENEA Lumina<br/>FastAPI + enrutador"]
  S --> D["12 documentos ficticios<br/>D01-D12"]
  S --> T["Trazas locales<br/>SQLite"]
  S -. "opcional: HTTPS + clave" .-> R["Proveedor remoto<br/>OpenCode Go<br/>DeepSeek V4.1 Flash 1017"]
  subgraph X["Fuera del runtime del Demo Day"]
    A["Aula virtual<br/>solo para entregar"]
    N["Perfil Demo Day: local-only,<br/>sin red, sin clave"]
  end
  S -. "no depende" .-> N
```

**Qué decide:** quién usa el sistema, qué datos locales consume y qué servicios quedan fuera. **Qué no decide:** la calidad del modelo, el tamaño de los contenedores ni el flujo interno; eso está en las secciones 3 a 7.

---

## 3. Vista C4 de contenedores

La vista usa la misma notación C4 simplificada en `flowchart`; cada contenedor declara su responsabilidad, tecnología y justificación.

| Contenedor | Responsabilidad | Tecnología | Por qué |
|---|---|---|---|
| Interfaz web mínima | Mostrar consulta, respuesta, cita, documento, traza y solicitud de aprobación | HTML + JavaScript, servida por FastAPI en `127.0.0.1:8000` | No requiere build, funciona sin internet y se puede grabar en el video; Angular queda fuera por tiempo |
| API | Validar, orquestar y exponer los cuatro endpoints | FastAPI + Uvicorn | El equipo ya tiene Python; OpenAPI ayuda a documentar; un solo proceso |
| Enrutador de inferencia | Elegir proveedor por regla, aplicar privacidad y respaldo | Python, dentro del proceso de la API | Una sola política, no dispersa en los adaptadores |
| Proveedor local | Generar respuestas cortas y JSON de decisión | llama.cpp con Qwen2.5-0.5B-Instruct Q8_0, en CPU, endpoint OpenAI-compatible `/v1/chat/completions` `[S5]` | Menor memoria y arranque que PyTorch; el modelo ya fue probado en las misiones |
| Proveedor remoto | Generar respuestas o reparar JSON cuando el local no basta | OpenCode Go con DeepSeek V4.1 Flash 1017, endpoint OpenAI-compatible `https://opencode.ai/inference/go/openai/v1/chat/completions` `[S15][S16]` | Calidad mayor para JSON y herramientas; incluido en la suscripción Go; opcional y apagado en el Demo Day |
| Índice documental | Recuperar fragmentos con metadatos y filtrar por estado | BM25 (`rank_bm25`) + embeddings MiniLM (`paraphrase-multilingual-MiniLM-L12-v2`) + filtro | El híbrido con filtro es la mejor recuperación medida en M03 |
| Almacén de trazas | Guardar consultas, recuperaciones, inferencias, respuestas, citas, pasos y aprobaciones | SQLite con WAL | Cero operación, archivo local, transacciones y consultas simples |
| Evaluación offline | Leer trazas y CSV de M03-M06 para el informe | Scripts locales, fuera del request | No debe competir con la demo en vivo |

```mermaid
flowchart TB
  subgraph P["Portátil Windows 11 · Ryzen 5 Pro · 16 GB"]
    UI["Interfaz web mínima<br/>HTML + JavaScript<br/>127.0.0.1:8000"]
    API["API FastAPI<br/>/chat · /aprobar · /trace · /health"]
    ROUTER["Enrutador de inferencia<br/>reglas · privacidad · respaldo"]
    LOCAL["Proveedor local<br/>llama.cpp · Qwen2.5-0.5B-Instruct Q8_0<br/>CPU"]
    IDX["Índice documental<br/>BM25 + MiniLM + filtro<br/>12 documentos"]
    DB["Almacén de trazas<br/>SQLite"]
    IGPU["iGPU AMD 2 GB<br/>no usada"]
  end
  REMOTE["Proveedor remoto<br/>OpenCode Go<br/>DeepSeek V4.1 Flash 1017<br/>HTTPS + clave + sesión"]
  UI --> API
  API --> UI
  API --> ROUTER
  ROUTER --> LOCAL
  ROUTER -. "opcional" .-> REMOTE
  API --> IDX
  API --> DB
  IGPU -. "sin ROCm verificado; no se usa" .-> LOCAL
```

**Qué decide:** los procesos y tecnologías que se ejecutan en el portátil, y el destino remoto opcional. **Qué no decide:** el orden interno de recuperación, prompt, agente y frenos; eso está en la sección 4.

### 3.1 Perfil Demo Day frente al objetivo

| Pieza | Objetivo | Perfil Demo Day | Estado |
|---|---|---|---|
| Interfaz web | HTML mínimo con cita y traza | Sí, si el video se graba desde el navegador | Deseable; el cuaderno es el fallback |
| API FastAPI | Cuatro endpoints | Sí, para el escenario 2 | Deseable; puede omitirse si se graba desde el cuaderno |
| Enrutador | Local-first con respaldo remoto opcional | `ATENEA_ROUTER_MODE=local_only` | Obligatorio |
| Proveedor local | Qwen2.5-0.5B-Instruct Q8_0 | Sí | Obligatorio si se quiere demo local |
| Proveedor remoto | OpenCode Go, DeepSeek V4.1 Flash 1017 (incluido en Go) | No | Apagado en el Demo Day |
| Índice híbrido | BM25 + MiniLM + filtro | Sí | Obligatorio para la evidencia |
| SQLite | Trazas, proveedor y aprobaciones | Sí | Obligatorio para el escenario 2 |
| Angular PWA | Aplicación instalable | No | Fuera de alcance |
| LoRA Lumina | Adaptador de lectura fácil | No | Fuera del camino crítico |

**Ficha, video y comprobaciones del M08.** El video es individual, de máximo 2:30, con seis segmentos (10/20/25/65/20/10 s). La ficha tiene 10 campos: 8 de contenido (participante, proyecto, problema y usuarios, modelo y justificación, instrucciones y arquitectura, fuentes y herramientas, resultados, limitaciones y controles) y 2 enlaces (desarrollo técnico y video). Las ocho comprobaciones previas están en `A\Módulo 08...\Prepara tu Demo Day.md`, líneas 73-85. La arquitectura no duplica esos documentos; el perfil Demo Day los asume y el video se graba desde el despliegue descrito en `UML.md` §7.

---

## 4. Componentes internos del backend

| Componente | Responsabilidad | Entradas | Salidas |
|---|---|---|---|
| Orquestador | Coordinar el ciclo, aplicar el modo `workflow` o `agente`, decidir el siguiente paso | Consulta validada, estado | Respuesta, traza, estado final |
| Enrutador de inferencia | Elegir proveedor por regla, comprobar privacidad, aplicar timeout y respaldo; evitar bucles | Tarea, estado de proveedores, sensibilidad del texto | `proveedor`, `modelo`, `motivo`, `fallback` |
| Recuperación | Normalizar, buscar BM25 y denso, fusionar y filtrar por estado | Texto de consulta | Fragmentos con `doc_id`, `fragmento_id`, `score`, `estado` |
| Prompt | Construir el prompt V3, delimitar documentos como datos y limitar tokens | Consulta + fragmentos | Mensajes para el proveedor |
| Adaptador Lumina | Reescribir en lectura fácil con el LoRA de M04 | Texto de respuesta | Texto adaptado; desactivado por defecto |
| Agente | Proponer una acción en JSON y ejecutar el ciclo; por defecto usa reglas | Estado, observaciones | Decisión, siguiente nodo |
| Herramientas | Ejecutar `consultar_documento`, `calcular`, `redactar_correo` | Argumentos validados | Observación o error controlado |
| Frenos | Máximo de pasos, repetición, salida inválida, aprobación, saneo y tiempo | Estado del ciclo | Parada o continuación |
| Filtro de salida | Verificar cita, datos numéricos, datos personales e inyección | Respuesta + fragmentos | Respuesta válida o abstención |
| Trazas | Persistir el evento de cada paso y de cada inferencia | Eventos | Registros en SQLite |
| Evaluación | Comparar baterías y calcular intervalos y kappa | CSV y trazas | Informe; no está en el request |

```mermaid
flowchart LR
  API["API FastAPI"] --> ORQ["Orquestador"]
  ORQ --> REC["Recuperación<br/>BM25 + denso + filtro"]
  ORQ --> PRO["Prompt V3<br/>+ few-shot"]
  ORQ --> AG["Agente / workflow"]
  AG --> TOOLS["Herramientas<br/>consultar · calcular · redactar"]
  AG --> BRAKE["Frenos<br/>pasos · repetición · esquema · aprobación"]
  AG --> ROUTER["Enrutador de inferencia"]
  PRO --> ROUTER
  ROUTER --> LOCAL["Proveedor local<br/>llama.cpp"]
  ROUTER -. "opcional" .-> REMOTE["Proveedor remoto<br/>OpenCode"]
  LOCAL --> OUT["Filtro de salida<br/>cita · datos · abstención"]
  REMOTE --> OUT
  REC --> OUT
  OUT --> TR["Trazas SQLite"]
  TR --> EVAL["Evaluación offline<br/>M03-M06"]
  ORQ -. "adaptador LoRA<br/>desactivado" .-> ADA["Adaptador Lumina<br/>PEFT, fuera del runtime"]
```

**Qué decide:** qué componente hace cada cosa y qué depende de qué. **Qué no decide:** el orden temporal de una consulta; eso está en la sección 7 y en los diagramas de secuencia.

### 4.1 Contrato del enrutador

| Aspecto | Definición |
|---|---|
| Entradas | `tarea` (`consulta_corta`, `seleccion_herramienta`, `reparar_json`, `resumen_largo`, `lote_evaluacion`, `accion_sensible`, `abstencion`), `texto_es_sensible`, `proveedor_preferido`, estado de salud de los proveedores |
| Salidas | `proveedor` (`local` o `remoto`), `modelo`, `motivo` (`regla_local`, `calidad_remota`, `respaldo_local`, `respaldo_remoto`, `sin_red`, `privacidad`), `fallback` (booleano) |
| Errores | `SinProveedorDisponible`, `TimeoutProveedor`, `ErrorAutenticacionRemota`, `ErrorCuotaRemota`, `ViolacionPrivacidad`, `CostoExcedido` |
| Regla de oro | Un solo respaldo por petición; nunca se alterna local→remoto→local; si ambos fallan, se devuelve un error controlado, no una respuesta inventada |

---

## 5. Contratos de API

Base: `http://127.0.0.1:8000`. Todas las respuestas son `application/json`. La interfaz se sirve en `GET /` y no forma parte del contrato de datos.

### 5.1 `POST /chat`

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
Contrato implementado (`backend/app/schemas.py`, `ChatEntrada` y `ChatSalida`; v1.3). El modo de ejecución ya no es `workflow`/`agente`: el workflow por reglas es el único (ADR-07). El campo `modo` elige entre respuesta con evidencia y modo abierto.

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `mensaje` | string | Sí | 1-500 caracteres; no vacío |
| `modo` | string | No | `evidencia` por defecto; `abierto` permite una respuesta general sin evidencia cuando la pregunta no es un tema del Instituto (ADR-16). Otro valor: 422 `modo_invalido` |

Respuesta 200:

| Campo | Tipo | Descripción |
|---|---|---|
| `consulta_id` | string | Identificador de la consulta |
| `traza_id` | string | Identificador de la traza (igual a `consulta_id`) |
| `respuesta` | string | Texto final, corto |
| `abstenida` | boolean | Verdadero si no hay evidencia |
| `motivo_abstencion` | string o null | `sin_evidencia`, `dato_no_soportado` o `cita_no_verificada` |
| `citas` | array | La evidencia citada. Cada cita: `doc_id`, `titulo`, `fragmento_id`, `texto`. La adjunta el programa desde la recuperación |
| `fuentes` | array, **obligatorio** | Alimenta el panel «Fuentes del Instituto»; no es una cita. Cada fuente: `doc_id`, `titulo`, `fragmento_id`, `citada`. Contiene los fragmentos recuperados con estado citable y `score > 0`, sin repetir, con la cita primero y `citada=true`. Es `[]` en abstención, en modo abierto, en reglas y sin evidencia |
| `proveedor` | string | `local`, `remoto` o `reglas` |
| `modelo` | string | Modelo que respondió, `extractivo`, `reglas`, `conversacional`, `sugerencias` o `no_disponible` |
| `requiere_aprobacion` | boolean | Verdadero si hay una acción sensible pendiente |
| `aprobacion_id` | string o null | Identificador de la solicitud |
| `accion_propuesta` | objeto o null | `herramienta`, `destinatario`, `asunto` y `cuerpo` del borrador pendiente |
| `latencia_ms` | integer | Tiempo total |
| `intencion` | string | `saludo`, `capacidades`, `agradecimiento`, `despedida`, `conversacion`, `consulta_documental`, `calculo`, `redactar_correo`, `abierto` o `sugerencias` |
| `sin_evidencia` | boolean | Verdadero solo en una respuesta general del modo abierto; entonces `citas=[]` y `fuentes=[]` |

**Invariantes de `fuentes`:** toda cita aparece en `fuentes` con `citada=true`; si `abstenida=true` o `sin_evidencia=true`, `fuentes=[]`. Se verifican en `backend/tests/test_fuentes.py`.

Errores: 400 `mensaje_vacio` o `mensaje_largo`; 422 `modo_invalido` o `validacion`; 500 `error_interno`. Cuerpo de error: `codigo`, `mensaje`, `traza_id`. Si ningún modelo puede responder en modo abierto, la respuesta es 200 con un mensaje controlado neutral (`modelo=no_disponible`), no 503. Los campos `sesion_id`, `proveedor`, `fallback`, `motivo_proveedor` y `costo_estimado_usd` de la v1.2 no están implementados (§9.1).

### 5.2 `POST /aprobar`

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `consulta_id` | string | Sí | Debe existir |
| `aprobacion_id` | string | Sí | Debe estar pendiente |
| `decision` | string | Sí | `aprobar` o `denegar` |
| `motivo` | string | No | Máximo 200 caracteres |

Respuesta 200: `consulta_id`, `aprobacion_id`, `estado` (`ejecutada` o `denegada`), `resultado` (texto o null), `traza_id`.

Errores: 404 `solicitud_no_encontrada`; 409 `solicitud_no_pendiente`; 422 `decision_invalida`; 500 `error_ejecucion`.

### 5.3 `GET /trace/{consulta_id}`

Respuesta 200: `consulta_id`, `iniciada_en`, `estado`, `pasos` (array de `numero`, `nodo`, `proveedor`, `modelo`, `herramienta`, `resultado`, `ms`), `recuperaciones` (array de `doc_id`, `score`, `estado_doc`), `citas`, `aprobaciones` (array de `decision`, `decidido_en`), `inferencias` (array de `proveedor`, `modelo`, `tokens_entrada`, `tokens_salida`, `costo_usd`, `allowance`, `fallback`, `motivo`), `latencia_total_ms`.

Errores: 404 `traza_no_encontrada`; 500 `error_lectura`.

### 5.4 `GET /health`

Respuesta 200: `status` (`ok` o `degradado`), `router` (`local_only`, `auto` o `remote_only`), `proveedores` (`local`: `estado`, `modelo`, `latencia_ms`; `remoto`: `estado`, `modelo`, `configurado`), `memoria_libre_gb`, `version`, `hora`. Si el proveedor local no responde: `status: degradado`; si además el remoto no está habilitado, 503. Si el remoto responde, el sistema sigue disponible con `proveedor=remoto`. Si no hay red: `remoto.estado: sin_red` y el sistema sigue en local.

**Qué decide:** la forma de hablar entre interfaz y API. **Qué no decide:** la lógica interna de recuperación, abstención o aprobación; eso está en las secciones 4 y 7.

---

## 6. Modelo de datos

SQLite con `PRAGMA journal_mode=WAL` y claves foráneas activas. Las tablas son locales y se borran al terminar la demostración.

| Tabla | Campos principales | Relación |
|---|---|---|
| `consultas` | `id` TEXT PK, `creada_en` TEXT, `texto_hash` TEXT, `modo` TEXT, `estado` TEXT | 1 a N `recuperaciones`, 1 a 1 `respuestas`, 1 a N `pasos`, 1 a 1 `trazas` |
| `respuestas` | `id` TEXT PK, `consulta_id` FK, `texto_redactado` TEXT NULL, `abstenida` INTEGER, `motivo` TEXT, `proveedor` TEXT NULL, `modelo` TEXT NULL, `fallback` INTEGER, `costo_usd` REAL NULL, `latencia_ms` INTEGER | 1 a N `citas` |
| `recuperaciones` | `id` TEXT PK, `consulta_id` FK, `doc_id` TEXT, `fragmento_id` TEXT, `score` REAL, `estado_doc` TEXT, `posicion` INTEGER | N a 1 `consultas` |
| `citas` | `id` TEXT PK, `respuesta_id` FK, `doc_id` TEXT, `fragmento_id` TEXT, `titulo` TEXT | N a 1 `respuestas`; N a 1 `recuperaciones` |
| `pasos` | `id` TEXT PK, `consulta_id` FK, `numero` INTEGER, `nodo` TEXT, `proveedor` TEXT NULL, `modelo` TEXT NULL, `herramienta` TEXT NULL, `argumentos_json` TEXT NULL, `resultado` TEXT NULL, `error` TEXT NULL, `ms` INTEGER | N a 1 `consultas`; 1 a 0..1 `aprobaciones` |
| `inferencias` | `id` TEXT PK, `consulta_id` FK, `paso_id` FK NULL, `proveedor` TEXT, `modelo` TEXT, `tokens_entrada` INTEGER, `tokens_salida` INTEGER, `costo_usd` REAL, `allowance` REAL NULL, `latencia_ms` INTEGER, `fallback` INTEGER, `motivo` TEXT, `error_codigo` TEXT NULL | N a 1 `consultas`; N a 1 `pasos` |
| `aprobaciones` | `id` TEXT PK, `paso_id` FK, `decision` TEXT, `decidido_por` TEXT, `decidido_en` TEXT, `motivo` TEXT | 1 a 1 `pasos` |
| `trazas` | `id` TEXT PK, `consulta_id` FK, `iniciada_en` TEXT, `estado` TEXT, `version_modelo` TEXT, `proveedor_final` TEXT NULL | 1 a 1 `consultas`; 1 a N `pasos` |

**Lo que NO se guarda:**
- El texto crudo de la consulta: se guarda `texto_hash` (SHA-256) y, si acaso, un extracto redactado de la demo.
- Nombres, documentos de identidad, correos, teléfonos, direcciones o cualquier dato personal.
- Credenciales, tokens, cookies, direcciones IP o agentes de usuario. **La clave remota nunca se escribe en SQLite, en la traza ni en los logs.**
- Los 12 documentos completos dentro de SQLite: viven en el índice y en archivos locales.
- El prompt interno completo si contiene rutas o secretos; solo se guarda su versión.
- Audio, video o imágenes del usuario.

**Retención:** las trazas se borran al terminar el Demo Day o a los 7 días, lo que ocurra primero. El `trace_id` que se muestra en la interfaz sirve para auditar la demo, no para conservar datos.

---

## 7. Flujo de una consulta

1. La interfaz envía `POST /chat` con el mensaje, el modo y, opcionalmente, `proveedor`.
2. La API valida longitud y caracteres; crea `consulta_id` y `traza_id`.
3. El orquestador normaliza el texto y consulta el índice híbrido con `k=4`.
4. La recuperación aplica el filtro por estado: excluye `Histórico`, `No verificado` y `Riesgo de seguridad`; conserva `Vigente` y `Complementario`.
5. El gate de evidencia tiene tres capas. Si alguna falla, se abstiene sin llamar al proveedor. Umbrales implementados (`backend/app/config.py`, `gate_score_norm_min` y `gate_cobertura_min`):
   - **capa a, evidencia léxica:** BM25 normalizado `>= 0,12` y cobertura de términos de la pregunta en el fragmento `>= 0,60`;
   - **capa b:** ausencia declarada en el documento;
   - **capa c:** cifra o costo que el fragmento no contiene (`dato_no_soportado`).

   El `score >= 0.30` de la v1.2 era coseno de MiniLM en M03 y no aplica a BM25 (ADR-13). Resultado de estos umbrales sobre el núcleo v1 (hash `35dd5a1089a5`), en `docs/evidencias/evaluacion_rag_2026-12-03_fase2.json`, bloque `oficial_nucleo_documental`:
   - `cobertura_respondibles` 19/22;
   - `abstencion_correcta` 9/12.

   Antes de redactar, el verificador de cita comprueba que el par documento/fragmento existe y tiene estado citable; si no, se abstiene con `cita_no_verificada`.
6. El enrutador clasifica la tarea y elige proveedor: local por defecto; remoto solo para `reparar_json`, `resumen_largo` o `seleccion_herramienta` si está habilitado, hay red, hay clave, la privacidad lo permite y el costo no excede el tope.
7. El prompt V3 recibe la consulta y los fragmentos delimitados como datos; el proveedor elegido genera una respuesta corta (máximo 120 tokens).
8. Si el proveedor local falla o supera `ATENEA_LOCAL_TIMEOUT_S`, el enrutador intenta **una vez** el remoto, si está permitido y la tarea no es sensible; si no, devuelve un error controlado o una abstención, nunca una respuesta inventada.
9. El filtro de salida verifica que los números y fechas de la respuesta aparezcan en los fragmentos; si no, sustituye por abstención. También bloquea correos, teléfonos y documentos de identidad.
10. La cita la escribe el programa: toma el `doc_id`, el título y el fragmento del resultado de recuperación y los adjunta a la respuesta. No depende de que el modelo escriba `[Dxx]`.
11. Si la decisión propone una herramienta sensible (`redactar_correo`), se crea una aprobación pendiente y el flujo se detiene. La interfaz muestra destinatario, asunto y argumentos. **Esta acción nunca se enruta al proveedor remoto.**
12. Si la persona aprueba, se ejecuta la herramienta y se registra; si deniega, no se ejecuta y se registra la denegación. La política por defecto es denegar.
13. La traza guarda recuperación, proveedor, modelo, tokens, costo, respuesta, citas, pasos, aprobación y latencia.
14. La interfaz muestra respuesta, cita, documento, proveedor/modelo y enlace a la traza.

| Escenario del M08 | Pasos que lo cubren | Resultado esperado |
|---|---|---|
| 1 · consulta que resuelve | 1-8, 10, 13-14 | Respuesta corta con cita de D09 o D02, proveedor local |
| 2 · pasar a la acción | 11-14 | Cálculo o borrador de correo con aprobación humana, proveedor local |
| 3 · límite | 4-5, 9, 13 | Abstención con motivo y sin cita inventada |

**Fuente del umbral y de las métricas de recuperación:** `A\Módulo 03...\Entrega_Mision_03\Documento_de_arquitectura_M03.pdf` (umbral `sim_maxima < 0.30` y métricas BM25/denso/híbrido) y `A\Módulo 03...\evidencias\atenea_u4_recuperacion.csv`. La latencia de 0,80 s sale de `atenea_u4_respuestas_base_v3.csv`, columna `seg_con`.

---

## 8. Inferencia híbrida

### 8.1 Contrato de configuración `.env`

Sin valores reales y sin claves escritas. La clave remota se lee del entorno; este documento solo nombra la variable.

| Variable | Propósito | Valor por defecto no secreto |
|---|---|---|
| `ATENEA_INFERENCE_PROVIDER` | Proveedor por defecto | `local` |
| `ATENEA_LOCAL_BASE_URL` | URL del servidor local compatible con OpenAI | `http://127.0.0.1:9931/v1` (llama.cpp; Ollama usa `http://127.0.0.1:11434/v1`) `[S4][S5]` |
| `ATENEA_LOCAL_MODEL` | Nombre del modelo local | `qwen2.5-0.5b-instruct-q8_0` |
| `ATENEA_LOCAL_TIMEOUT_S` | Tiempo máximo del proveedor local | `20` |
| `ATENEA_REMOTE_ENABLED` | Habilita el proveedor remoto | `false` (el Demo Day no lo usa) |
| `ATENEA_REMOTE_PLAN` | Plan del proveedor remoto | `go` (OpenCode Go; el pay-as-you-go usa crédito) |
| `ATENEA_REMOTE_BASE_URL` | URL de OpenCode Go compatible con OpenAI | `https://opencode.ai/inference/go/openai/v1` `[S15][S16]` |
| `ATENEA_REMOTE_MODEL` | Modelo remoto incluido en Go | `deepseek-v4.1-flash` (DeepSeek V4.1 Flash 1017) `[S14][S15]` |
| `ATENEA_REMOTE_API_KEY` | Clave de OpenCode Go | Se lee del entorno; no se escribe en el documento |
| `ATENEA_REMOTE_SESSION_HEADER` | Cabecera de sesión que exige Go | `x-opencode-session` `[S15][S16]` |
| `ATENEA_REMOTE_USER_AGENT` | User-Agent propio que identifica a ATENEA | `ATENEA-Lumina/1.1` `[S15]` |
| `ATENEA_REMOTE_TIMEOUT_S` | Tiempo máximo del proveedor remoto | `20` |
| `ATENEA_RETRIES` | Reintentos por proveedor | `1` |
| `ATENEA_ROUTER_MODE` | Modo del enrutador (solo actúa en modo abierto sin evidencia; ADR-14) | `local_only` por defecto y en Demo Day; `auto` o `remote_only` en desarrollo |
| `ATENEA_LOCAL_PRESUPUESTO_TOKENS` | Tokens de entrada (prompt de sistema + pregunta) más `ATENEA_LLM_MAX_TOKENS` hasta los que `auto` intenta primero el local; por encima, el remoto si está disponible | Sin valor por defecto en el código: si falta, el local va primero y la traza registra `presupuesto_no_configurado`. Valor medido y propuesto: **1229** (`docs/evidencias/presupuesto_local_2026-12-03.json`, `propuesta.ATENEA_LOCAL_PRESUPUESTO_TOKENS`). Es la mayor entrada medida con latencia mediana ≤ 10 s y sin ninguna señal. Con el límite de 500 caracteres del mensaje, la entrada real queda muy por debajo (`propuesta.nota_alcance`) |
| `ATENEA_SENAL_REPETICION_MIN` | Proporción mínima de trigramas distintos; por debajo, la salida se rechaza como `repetitiva` | `0.6` (`docs/evidencias/senales_local_2026-12-03.json`, `ATENEA_SENAL_REPETICION_MIN_propuesto`: punto medio entre 0,4595 y 0,7326, con n=1 salida repetitiva; umbral débil) |
| `ATENEA_LLM_MAX_TOKENS` | Máximo de tokens de salida del local | `120` (`backend/app/config.py`) |
| `ATENEA_PRIVACY_ALLOW_REMOTE` | Permite enviar texto al remoto | `false` |
| `ATENEA_REMOTE_MAX_COST_USD` | Tope de Extra Usage (no aplica al allowance de Go) | `0.05` |
| `ATENEA_MAX_REMOTE_CHARS` | Tamaño máximo del texto enviado al remoto | `8000` |

**Modelo remoto:** el proveedor es **OpenCode Go**; el modelo es DeepSeek V4.1 Flash 1017. OpenCode Go lo expone como `opencode-go/deepseek-v4.1-flash` en la TUI y con el ID `deepseek-v4.1-flash` en la API; el checkpoint subyacente es `deepseek/deepseek-v4.1-flash-1017` `[S14][S15]`. La base de Go es `https://opencode.ai/inference/go/openai/v1`; el adaptador usa el `sesion_id` de la conversación como `x-opencode-session` y envía un User-Agent propio `ATENEA-Lumina/1.1` `[S15][S16]`. En `.env` se usa `deepseek-v4.1-flash`; no se pone el nombre del checkpoint como ID. No se usa la API directa de DeepSeek.

**Verificación real (2 de diciembre de 2026, 20:02 -05; CLI 20:21).** El detalle está en `B\docs\VERIFICACION_PROVEEDOR.md`. Resultados: `/go/openai/v1` existe; `GET /go/openai/v1/models` devuelve `id=deepseek-v4.1-flash`, `name=DeepSeek V4.1 Flash 1017`, `canonical_id=deepseek/deepseek-v4.1-flash-1017`; el chat de Go sin `x-opencode-session` responde 400 `MissingSessionID`; con sesión y sin clave responde 401 `OpenCode Go requires an API key`; el CLI de OpenCode con Go almacenado respondió `ok` con costo 0 y salida real registrada en `docs/evidencias/opencode_cli_go_2026-12-02.txt`. La llamada `curl` autenticada queda pendiente porque la clave no estaba visible en el entorno de este proceso; no se extrajo del CLI.

**Verificación real desde la aplicación (3 de diciembre de 2026, 06:28 UTC; tarea 7.2).** Configuración: `remote_only`, `ATENEA_REMOTE_ENABLED=true` y la clave solo en el entorno del proceso servidor. Pregunta en modo abierto: «¿Qué es la fotosíntesis?». Resultado:
- HTTP 200, `proveedor=remoto`, `modelo=deepseek-v4.1-flash`;
- 2.797 ms de latencia de la app (2.838 ms en el cliente);
- `sin_evidencia=true` y `citas=[]`.

La búsqueda booleana de la clave, la sesión, el esquema de autorización y el dominio del proveedor dio `false` en la evidencia, en el log del servidor y en SQLite (`docs/evidencias/opencode_go_app_2026-12-03.json`). Camino de fallo, probado contra el proveedor real con una clave ficticia:
- `remoto_auth`;
- `/health` pasa a `estado: error` con `ultimo_error: remoto_auth`;
- la respuesta es el mensaje controlado y la siguiente consulta no reintenta (`docs/evidencias/opencode_go_fallo_controlado_2026-12-03.json`).

**El remoto queda verificado para el modo abierto.** Sigue fuera del Demo Day (ADR-12).

**Regla de la clave:** la aplicación lee `ATENEA_REMOTE_API_KEY` del entorno y construye la cabecera `Authorization: Bearer <valor>` `[S1]`. Nunca se imprime, se guarda en SQLite ni se devuelve en `/health`.

### 8.2 Reglas del enrutador

| Tarea | Proveedor | Motivo | Costo relativo | Latencia esperada |
|---|---|---|---|---|
| Consulta corta con evidencia | Local | Determinista, sin red; 0,5B suficiente para redactar | 0 | 1-9 s según longitud |
| Selección de herramienta | Local, workflow por reglas; remoto solo en modo agente | El agente 0.5B resolvió 2/14; el workflow 9/14 (M06) | 0 con Go (allowance) | <0.2 s (reglas) / 1-3 s + red (remoto) |
| Reparación de JSON inválido | Remoto, si está permitido; si no, reintento local y fallback a workflow | El 0.5B produjo 11/14 salidas inválidas sin ejemplos (M06); el remoto tiene salida estructurada | 0 con Go (allowance) | 1-3 s + red |
| Resumen de documento largo | Remoto, solo con texto ficticio; si no está permitido, resumen extractivo local o abstención | El local tiene contexto y calidad limitados; el remoto resume mejor | 0 con Go (allowance) | 2-5 s + red |
| Lote de evaluación | Local para 60 consultas; remoto solo para una muestra de calibración | El local es gratis; el remoto consume allowance de Go | 0 con Go; Extra Usage si se agota | Minutos en local; 1-2 min remoto |
| Acción sensible | Local, nunca remoto | Privacidad y control; la aprobación es local | 0 | <0.1 s + humano |
| Fuera de alcance | Local, gate determinista | No se llama al modelo; se abstiene | 0 | <0.1 s |
| Respuesta final (caso normal) | Local; el remoto solo entra por la política de respaldo (8.3), no por regla de tarea | Evitar dependencia de red en la demo | 0 con Go (allowance) | 1-9 s |

**Fuente de las cifras de M06 en esta tabla:** `A\Módulo 06...\evidencias\atenea_u7_resumen.csv` (tarea_ok 9/14 del workflow y 2/14 del agente) y `atenea_u7_ejecuciones.csv` (salidas inválidas sin ejemplos). El detalle está en la sección 11.1.

**Costo con OpenCode Go:** la suscripción Go cuesta USD 10/mes y DeepSeek V4.1 Flash 1017 está incluido; el costo marginal por consulta es 0 dentro del allowance mensual. Cada respuesta reporta `opencode.allowance` con lo que consumió `[S15]`. El límite mensual exacto de este modelo está en `https://opencode.ai/console/go#limits`; no consta en la página de documentación consultada. Si se agota, `Extra Usage` cobra a precio pay-as-you-go (referencia: USD 0,12 por 1M de entrada y USD 0,48 por 1M de salida `[S2]`); una consulta de 1.000/200 tokens costaría entonces USD 0,000216, pero eso no es un cargo normal con Go.

### 8.3 Política de respaldo

> **Enmendada por ADR-14 (v1.3).** En el modo abierto, la tabla siguiente queda sustituida por el router de ADR-14:
> - `local_only`: solo local;
> - `remote_only`: solo remoto, sin respaldo local;
> - `auto`: local primero si cabe en `ATENEA_LOCAL_PRESUPUESTO_TOKENS`; remoto si se excede o si el local se rechaza por una señal; nunca local después del remoto.
>
> Un dato personal ya no bloquea el remoto: se enmascara. La tabla se conserva como registro de la v1.2.

| Caso | Detección | Comportamiento | Qué ve el usuario |
|---|---|---|---|
| El local falla o tarda demasiado | Timeout `ATENEA_LOCAL_TIMEOUT_S` o error de conexión | Si la tarea no es sensible, el remoto está habilitado, hay red, la privacidad lo permite y hay allowance (o Extra Usage dentro del tope), se intenta **una vez**; si no, se devuelve abstención o 503 | Respuesta con `fallback=true`, o mensaje de indisponibilidad |
| El remoto no responde | 401/403/429/5xx o timeout | Se registra el error, se deshabilita el remoto para la sesión y se sigue en local si el local está sano; si no, 503 | Respuesta local con `proveedor=local`; `/health` muestra `remoto: degradado` |
| No hay red | Comprobación de salud del remoto o error de DNS/conexión | El remoto queda deshabilitado; el sistema sigue en local; no se bloquea el arranque | “Modo local sin red”; la demo funciona |
| Ambos fallan | Local y remoto sin respuesta | 503 `inferencia_no_disponible`; no se inventa una respuesta | Mensaje de error controlado y `traza_id` |
| El texto tiene datos personales | Filtro previo al envío | Se bloquea el remoto y se usa local o se abstiene | “No se envía a un proveedor externo” |
| El costo de Extra Usage excede el tope | Acumulado de `usage.cost` > `ATENEA_REMOTE_MAX_COST_USD` | Se deshabilita el remoto; se sigue en local si está sano; si no, 503 | “Proveedor remoto desactivado por costo” |

**Garantía del Demo Day:** `ATENEA_ROUTER_MODE=local_only` y `ATENEA_REMOTE_ENABLED=false`. El arranque no comprueba la red; el proveedor local se precarga; el sistema funciona sin internet. El usuario tiene OpenCode Go y puede encender el remoto en desarrollo; el perfil Demo Day lo apaga. Si se enciende, el modo `auto` solo se usa en desarrollo.

### 8.4 Privacidad

> **Enmendada por ADR-14 (v1.3).** El filtro previo ya no bloquea: enmascara.
> - Correo, teléfono, documento, dirección y nombre tras «me llamo», «soy», «mi nombre es» o «de parte de» se sustituyen por `[correo]`, `[telefono]`, `[documento]`, `[direccion]` y `[nombre]`, antes del cuerpo remoto y antes de SQLite (`backend/app/db.py`, `redactar_pii`).
> - Al remoto solo van el prompt de sistema general y la pregunta enmascarada, nunca documentos, fragmentos, citas, trazas ni borradores.
> - Es de mejor esfuerzo: un nombre sin esas frases pasa. No se promete anonimato.
> - Un mensaje con «correo» o una dirección de correo va a `redactar_correo`, con aprobación, y no llega al remoto.
>
> Pruebas: `backend/tests/test_pii.py`.

- **Se puede enviar al remoto:** texto ficticio, consultas redactadas y fragmentos de los 12 documentos marcados como ficticios.
- **No se puede enviar:** nombres, documentos de identidad, correos, teléfonos, direcciones, credenciales, trazas, aprobaciones, datos reales de estudiantes, prompts internos con rutas o secretos.
- **Filtro previo:** expresiones regulares para correo, teléfono y documento; si hay coincidencia, `remote_allowed=false` y se registra `privacidad`.
- **Requisito de Go:** el owner o admin del workspace debe habilitar la región **Global** en Settings > Privacy para DeepSeek V4.1 Flash; si no, el modelo puede quedar bloqueado `[S15]`.
- **Retención del proveedor:** OpenCode Go lista DeepSeek V4.1 Flash con retención 0 días (ZDR; acuerdo vigente hasta el 31 de diciembre de 2026) `[S15]`; la versión free también declara zero-retention `[S2]`. Aun así, la regla es enviar solo texto ficticio.
- **Por defecto:** `ATENEA_PRIVACY_ALLOW_REMOTE=false`; el Demo Day nunca envía nada.

### 8.5 Observabilidad

Cada inferencia registra: `proveedor`, `modelo`, `latencia_ms`, `tokens_entrada`, `tokens_salida`, `costo_usd`, `allowance`, `fallback`, `motivo`, `error_codigo`. Nunca registra la clave, el prompt completo ni la respuesta con datos personales. Con Go se registra `opencode.allowance` (lo que consumió la petición) `[S15]`; `usage.cost` se usa para el costo real o Extra Usage `[S1]`; si no, se estima con los precios de `[S2]` y se marca como estimado.

---

## 9. Decisiones (ADR)

### ADR-01 · Motor de inferencia

- **Contexto:** 16 GB nominales (14.890.291.200 bytes visibles, 13,87 GiB), Ryzen 5 PRO 4650U, iGPU de 2 GB; la inferencia debe ser local y en CPU. La iGPU no tiene soporte verificado para esta configuración en la matriz de ROCm 10.2 `[S11]`; AMD documenta iGPU solo con ROCm, DirectML o Lemonade `[S10]`, y DirectML exige convertir a ONNX `[S13]`, no un GGUF de llama.cpp.
- **Decisión:** usar llama.cpp con GGUF en CPU como proveedor local; si el GGUF no está descargado o no rinde, el adaptador `ProveedorLocalPyTorch` usa el modelo int8 ya medido en M06. El motor queda detrás de la interfaz `ProveedorInferencia` para poder cambiar a Ollama o PyTorch.
- **Alternativas:** transformers + PyTorch int8 (ya medido en M06: 11,92 tok/s); Ollama (más instalación y un servicio extra, pero mismo contrato OpenAI `[S4]`); API remota (opcional, ver ADR-09; no es el camino del Demo Day).
- **Consecuencias:** el GGUF Q8_0 ya se midió en este Ryzen con llama.cpp b12774: 45,46 tok/s de generación, 0,327 s de TTFT en frío y 670,5 MB de RSS máximo (`docs/evidencias/llamacpp_medicion_2026-12-02.csv`); si no está listo, el fallback PyTorch int8 funciona pero consume más RAM; el LoRA de M04 no se puede usar sin conversión; la cifra de 11,92 tok/s es de PyTorch int8, no de llama.cpp. La iGPU queda fuera: no se verificó soporte y no compensa por 2 GB.

### ADR-02 · Modelo y cuantización

**Tabla de decisión.** Tamaños de archivo tomados de las fichas GGUF de Qwen `[S6][S7][S8]`; la fila Q8_0 de 0.5B está medida en este Ryzen con llama.cpp b12774 el 2 de diciembre de 2026 (`docs/evidencias/llamacpp_medicion_2026-12-02.csv`). Las demás filas usan la RSS de referencia de `[S9]` y siguen siendo estimaciones, no medidas en este equipo.

| Modelo | Parámetros | Q4_K_M | Q5_K_M | Q8_0 | RAM medida (RSS) | tok/s esperado | Veredicto |
|---|---:|---:|---:|---:|---|---|---|
| Qwen2.5-0.5B | 0,49 B | 491 MB | 522 MB | 676 MB | 624 MiB (Q4) / 1.131 MiB (Q8) `[S9]` | 12,0 estimado (Q4) / 8,7 estimado (Q8); 11,92 medido en int8 PyTorch (0,494 GB) | No usar: base sin ajuste a instrucciones |
| Qwen2.5-0.5B-Instruct | 0,49 B | 491 MB | 522 MB | 675,7 MB | **670,5 MB (Q8) medidos en este Ryzen** | **45,46 tok/s (Q8) medidos**; 11,92 medidos en int8 PyTorch (0,494 GB); 0.5B Q4 no medido | **Recomendado para el Demo Day con workflow** |
| Qwen2.5-1.5B-Instruct | 1,54 B | 1,12 GB | 1,29 GB | 1,89 GB | 2.042 MiB (Q4) / 3.395 MiB (Q8) `[S9]` | 5,3 (Q4) / 3,1 (Q8) | Upgrade de calidad no medido; solo si se prueba antes |
| Qwen2.5-3B-Instruct | 3,09 B | 2,10 GB | 2,44 GB | 3,62 GB | 3.855 MiB (Q4) `[S9]` | 2,8 (Q4) / 1,6 (Q8) | No viable para una demo en vivo |

- **Contexto:** la Misión 06 midió 11,92 tok/s con int8 en CPU y 4,96 tok/s con fp32 (`A\Módulo 06...\evidencias\atenea_u7_velocidad.csv`). La cuantización de 8 bits conservó 5/5 textos; 4 bits, 1/5; 3 bits, 0/5 (`atenea_u7_cuantizacion.csv`). La medición de llama.cpp b12774 en este Ryzen dio 45,46 tok/s de generación (mediana de 3 ejecuciones), 160,28 tok/s de prompt, 0,327 s de TTFT en frío y 670,5 MB de RSS máximo; el detalle está en `docs/evidencias/llamacpp_medicion_2026-12-02.csv` y `.json`.
- **Decisión:** Qwen2.5-0.5B-Instruct Q8_0 para el Demo Day. Es el único con velocidad y RSS medidos en este equipo con el motor del diseño (llama.cpp), además de ser el modelo usado en M03-M06.
- **Alternativas:** 1.5B Q4 como mejora de calidad, pero no está medido en este equipo y su RSS de referencia es 2,0 GiB; 3B Q4 sube a 3,8 GiB de RSS y baja a ~2,8 tok/s (estimación por proporción, no medida).
- **Consecuencias:** el 0.5B no es fiable para elegir herramientas: el agente de M06 resolvió 2/14 y sin ejemplos produjo 11/14 salidas inválidas (`atenea_u7_resumen.csv`, `atenea_u7_ejecuciones.csv`). Por eso el diseño usa un **workflow por reglas** y el modelo solo redacta; si se exige que el modelo elija, el mínimo candidato es 1.5B y hay que probarlo. El 0.5B tampoco cita: 0/12 en M03 (`atenea_u4_revision_automatica.csv`); por eso la cita la adjunta el programa. La recomendación es condicional: si la calidad para elegir herramienta es un requisito duro, ningún modelo probado la cumple; el 1.5B es la apuesta, no una certeza. La velocidad ya no es el cuello de botella; la calidad y la abstención sí.

### ADR-03 · Framework del backend

- **Contexto:** el equipo ya tiene Python, recuperación, CSV y cuadernos; el tiempo es corto.
- **Decisión:** FastAPI + Uvicorn, un solo proceso, con la interfaz estática servida por la misma aplicación.
- **Alternativas:** Flask (más simple, menos validación automática); Streamlit (interfaz rápida, pero mezcla UI y lógica); solo cuaderno (válido para el video, no para el escenario 2 con HTTP).
- **Consecuencias:** se obtiene validación Pydantic, OpenAPI y recarga en desarrollo; el despliegue es local y no requiere contenedores.

### ADR-04 · Frontend

- **Contexto:** el M08 acepta notebooks, interfaces o aplicaciones web; el tiempo no alcanza para Angular PWA.
- **Decisión:** HTML + JavaScript mínimo, sin build, servido por FastAPI. Una caja de texto, tres botones de escenario, la respuesta, la cita, el documento, el proveedor/modelo y la traza.
- **Alternativas:** Angular 21 PWA (fuera de tiempo y de necesidad); Streamlit (otra dependencia); cuaderno (fallback si la interfaz no se termina).
- **Consecuencias:** no hay PWA instalable ni offline install; la demo funciona en el navegador local y se puede grabar. El `IDEA.md` decía Angular; se corrige en la ficha del M08.

### ADR-05 · Abstención

- **Contexto:** el prompt V3 no basta: 4/4 fallos en «sin respuesta documental» (M05) y 0/12 citas (M03).
- **Decisión:** tres capas deterministas antes y después del modelo: filtro por estado, gate de evidencia (`score >= 0.30`) y verificador de afirmaciones numéricas contra los fragmentos. Si una capa falla, se abstiene con motivo. La cita la adjunta el programa.
- **Alternativas:** confiar solo en el prompt (falla); umbral único (solo atrapa P10; P03, P04, P05 y P09 puntúan alto sin respuesta); modelo más grande (más lento y no garantiza abstención).
- **Consecuencias:** más código y más pruebas, pero el comportamiento es auditable. No se promete que la abstención esté resuelta: se mide y se declara.

### ADR-06 · Política de aprobación

- **Contexto:** `redactar_correo` es la única herramienta sensible; el M06 exige que no se ejecute sin aprobación.
- **Decisión:** la aprobación vive en el programa, no en el prompt. El grafo/API se detiene, crea una solicitud pendiente y espera `POST /aprobar`. La política por defecto es denegar; sin respuesta, la solicitud expira y se deniega. La acción sensible nunca se enruta al proveedor remoto.
- **Alternativas:** instrucción en el prompt (el modelo puede ignorarla); auto-aprobación (inaceptable); aprobación fuera de la traza (no auditable).
- **Consecuencias:** se necesita una persona en la demo; el video puede mostrar denegar y aprobar; cada decisión queda en `aprobaciones`.

### ADR-07 · Agente o workflow

- **Contexto:** el agente de M06 resolvió 2/14; el workflow fijo, 9/14. El M07 propone comparar ambos.
- **Decisión:** el modo por defecto del Demo Day es `workflow` por reglas. El modo `agente` queda disponible para la comparación y para el informe de M07, no para la demo principal.
- **Alternativas:** agente LLM por defecto (más vistoso, menos fiable); pipeline lineal (no decide); workflow (predecible y suficiente).
- **Consecuencias:** el escenario 2 muestra el workflow y el freno, no un agente autónomo; la narrativa es honesta y coincide con los datos.

### ADR-08 · Adaptador LoRA

- **Contexto:** el adaptador de M04 es un PEFT de PyTorch; el motor del Demo Day es llama.cpp. La revisión humana de M04 favorece al few-shot (1,83/1,58/1,67 frente a 1,58/0,92/0,92).
- **Decisión:** el adaptador queda fuera del camino crítico y desactivado por defecto. Se conserva como evidencia y como componente opcional si se convierte a GGUF y se prueba.
- **Alternativas:** incluir PyTorch + PEFT (más memoria y un segundo runtime); convertir el LoRA a GGUF (trabajo extra no probado); omitirlo del todo (pierde la evidencia de M04).
- **Consecuencias:** el Demo Day no muestra el LoRA en vivo; la ficha explica por qué. Si el tiempo alcanza, se prueba después del evento, no antes.

### ADR-09 · Inferencia híbrida

> **Enmendado por ADR-16 (2026-12-03):** el remoto también puede producir la respuesta general del modo abierto, con las condiciones de ADR-16.

- **Contexto:** el 0.5B local es rápido y barato, pero falla en JSON y en la elección de herramientas; un modelo remoto puede cubrir esas tareas. El usuario paga OpenCode Go y DeepSeek V4.1 Flash 1017 está incluido en la suscripción. Go está orientado a agentes de código; ATENEA lo usa solo en desarrollo/evaluación, con volumen bajo, y la demo no lo usa. La capa gratuita de OpenCode no se puede usar desde un cliente externo: “Free-tier chat models are only available from within OpenCode; other clients receive HTTP `403`, even with an API key. Use paid models or a Go subscription from other clients.” `[S1]`.
- **Decisión:** proveedor local por defecto y remoto opcional, seleccionables desde `.env`. El modelo remoto es DeepSeek V4.1 Flash 1017, ID `deepseek-v4.1-flash` en OpenCode Go; base `https://opencode.ai/inference/go/openai/v1`, cabecera `x-opencode-session` y consumo medido en `opencode.allowance` `[S15][S16]`. El enrutador usa reglas explícitas (sección 8.2). El remoto se usa solo para `reparar_json`, `resumen_largo` y, si se habilita el modo agente, `seleccion_herramienta`. El Demo Day corre en `local_only`.
- **Alternativas:** solo local (más simple, pero el JSON y las herramientas siguen mal); solo remoto (depende de red y clave; no cumple el requisito offline); híbrido con enrutador (más complejo, pero cubre ambos).
- **Consecuencias:** se añaden dos adaptadores, un enrutador, una política de privacidad y un presupuesto de allowance; el costo marginal es 0 dentro de Go, pero el límite mensual se puede agotar. A cambio, el sistema puede mejorar el JSON sin sacrificar la demo offline. Si el híbrido no aporta en la práctica, el modo `local_only` es la alternativa simple y es el que se muestra.

### ADR-10 · Abstracción de proveedor

- **Contexto:** llama.cpp, Ollama y OpenCode exponen el mismo endpoint OpenAI `/v1/chat/completions`, con campos y modelos distintos `[S1][S4][S5]`.
- **Decisión:** una interfaz `ProveedorInferencia` con `chat(mensajes, opciones)` y `health()`. Adaptadores: `ProveedorLocalLlamaCpp`, `ProveedorLocalPyTorch` (respaldo con el int8 de M06), `ProveedorOllama` (opcional) y `ProveedorRemotoOpenCode`. El enrutador depende de la interfaz, no del proveedor.
- **Alternativas:** SDKs directos por proveedor (más código duplicado); LiteLLM (otra dependencia y otra capa); un solo proveedor (no cumple el híbrido).
- **Consecuencias:** el contrato común reduce el cambio de proveedor a una variable de entorno; se pueden usar dobles de prueba; el adaptador remoto debe mapear errores 401/403/429/5xx a errores del dominio.

### ADR-11 · Regla de privacidad

> **Enmendado por ADR-14 (2026-12-03):** el remoto ya no se bloquea por datos personales. Se enmascaran y se envía la pregunta. Se mantiene la prohibición de enviar trazas, aprobaciones, documentos y prompts internos.

- **Contexto:** los documentos son ficticios, pero el sistema puede recibir consultas reales; enviar texto a un proveedor externo cambia el riesgo.
- **Decisión:** `ATENEA_PRIVACY_ALLOW_REMOTE=false` por defecto. Solo se envía texto ficticio o redactado; un filtro previo bloquea correos, teléfonos, identificaciones y datos personales. La clave nunca se registra.
- **Alternativas:** remoto por defecto (más calidad, más riesgo); sin remoto (más simple, menos calidad en JSON); anonimización agresiva (pierde contexto y puede romper la cita).
- **Consecuencias:** algunas consultas no se benefician del remoto; la regla es auditable y se prueba con casos de PII. En el Demo Day no se envía nada.

### ADR-12 · Perfil Demo Day local-only

- **Contexto:** el M08 exige una demostración funcional y el `VIABILIDAD.md` concluye que el video debe grabarse antes del 3 de diciembre a las 09:00; no hay tiempo para depender de red o de una clave.
- **Decisión:** el perfil Demo Day usa `ATENEA_INFERENCE_PROVIDER=local`, `ATENEA_REMOTE_ENABLED=false` y `ATENEA_ROUTER_MODE=local_only`. El arranque no comprueba la red. El remoto queda para desarrollo y evaluación.
- **Alternativas:** demo híbrida (más vistosa, más frágil); demo solo remota (no cumple offline); demo local con remoto de respaldo (complejidad innecesaria para 2:30).
- **Consecuencias:** la demo es reproducible sin internet; la historia del híbrido se explica en la arquitectura, no se depende de ella. Si se quiere mostrar el remoto, se hace en una grabación aparte, no en el video principal.

### ADR-13 · Recuperación: BM25 frente a embeddings

- **Contexto:**
  - La recuperación implementada es solo BM25 con filtro por estado (`backend/app/rag.py`); la v1.2 describía BM25 + MiniLM.
  - El umbral 0,30 de M03 era coseno de MiniLM.
- **Decisión:** mantener BM25 y medir en el `nucleo_fijo` versionado (`backend/data/evaluacion.json`, v1, hash `35dd5a1089a5`). Los umbrales se recalibran solo con el bloque `calibracion` (P01-P12), nunca con el núcleo.
- **Resultado sobre el núcleo v1** (`docs/evidencias/evaluacion_rag_2026-12-03_fase2.json`, `oficial_nucleo_documental`; igual con el modelo local en `evaluacion_rag_2026-12-03_modelo_local_fase2_modelo_local.json`):

  | Métrica | Valor |
  |---|---|
  | Recall@4 | 22/22 |
  | MRR | 0,9773 |
  | Precisión de cita | 18/22 |
  | Abstención correcta | 9/12 |
  | Afirmaciones no soportadas | 0/22 |
  | Citas inválidas | 0/22 |
  | Cobertura de respondibles | 19/22 |

  La recuperación no es el cuello de botella; las pérdidas vienen del gate y de la elección de cita.
- **Alternativas:**
  - **MiniLM ya:** otra dependencia y otro modelo en memoria, sin medir en este equipo.
  - **Bajar umbrales:** sobreajuste sin un núcleo separado.
- **Consecuencias:** MiniLM solo entra si una comparación sobre la misma versión del núcleo muestra mejora.

### ADR-14 · Router de dos modelos y datos personales (enmienda ADR-11)

- **Contexto:**
  - El modo abierto podía usar el remoto sin una política explícita: `auto` intentaba primero el remoto.
  - ADR-11 bloqueaba el remoto ante datos personales.
  - El usuario decidió (2026-12-03): `auto` con dos modelos según tokens y calidad, `remote_only` sin local, y enmascarar en vez de bloquear.
- **Decisión:** un router interno (`backend/app/router.py`), sin LiteLLM ni proxy. Solo actúa en modo abierto sin evidencia.
  - **`local_only`:** solo local.
  - **`remote_only`:** solo remoto. Si no está configurado, está bloqueado, falla o su salida se rechaza, la respuesta es el mensaje controlado neutral y el local nunca se llama.
  - **`auto`:** el local va primero si la entrada estimada (`POST /tokenize` de llama-server, o caracteres / 3,15 marcado `estimado=true`) más `ATENEA_LLM_MAX_TOKENS` cabe en `ATENEA_LOCAL_PRESUPUESTO_TOKENS`, o si la variable no existe. El remoto entra si se excede el presupuesto o si el local se rechaza. Si se excede y no hay remoto, se intenta el local con el motivo `presupuesto_excedido_sin_remoto`. Cada proveedor se intenta una vez y nunca se vuelve al local después del remoto.
  - **Señales de rechazo**, iguales para los dos proveedores (`backend/app/senales.py`): `vacia`, `truncada` (`finish_reason=length`), `larga` (> 700 caracteres), `repetitiva` (`ATENEA_SENAL_REPETICION_MIN`), `referencia_documento`, `dato_institucional` y `no_responde`.
  - **Datos personales:** se enmascaran antes del cuerpo remoto y de SQLite (§8.4).
  - **Bloqueo:** un `remoto_auth` (401 o 403) bloquea el remoto en el proceso.
  - **Traza:** un paso `router` con el orden, el motivo, los tokens estimados, el método y el presupuesto, y una fila de `inferencias` por intento.
- **Mediciones** (`docs/evidencias/senales_local_2026-12-03.json` y `presupuesto_local_2026-12-03.json`):
  - llama-server envía `finish_reason` y ofrece `POST /tokenize`;
  - 3 de 12 salidas normales del local a 120 tokens terminaron con `finish_reason=length` y serían rechazadas como `truncada`;
  - las entradas de 2714 y 3539 tokens superan el timeout local de 20 s (`propuesta.limite_observado`).
- **Alternativas:**
  - **LiteLLM o proxy externo:** otra dependencia y más superficie para la clave.
  - **Respaldo ciego remoto→local:** no aprovecha el local cuando basta.
  - **Bloquear por PII:** rechazado por el usuario.
- **Consecuencias:**
  - Las señales son heurísticas: no garantizan ausencia de alucinación en ningún proveedor.
  - Una respuesta general incorrecta del local puede pasar todas las señales. Ejemplo observado: «los animales… absorben luz solar» (`docs/evidencias/ui_teclado_420_red_2026-12-03.md`).
  - El umbral de repetición se apoya en una sola salida repetitiva.
  - Pruebas: `backend/tests/test_router.py`, `test_senales.py`, `test_pii.py` y `test_remoto_dotenv.py`.

### ADR-15 · Interfaz: chat con fuentes locales

- **Contexto:** la estética de buscador con fuentes ayuda a leer la evidencia, pero imitar un buscador web sugeriría que ATENEA consulta internet.
- **Decisión:**
  - Chat con turnos (`frontend/src/components/Conversacion.astro`): tarjeta de cita desde `citas[]` y panel «Fuentes del Instituto» desde `fuentes[]` (`Fuentes.astro`), con la citada distinguida de las consultadas.
  - Rótulo «N documentos locales» leído de `GET /health`.
  - Estado vacío con sugerencias, incluida «¿Qué puedo preguntar?»; esa intención se resuelve por reglas con una lista fija de ejemplos del núcleo.
  - Traza por mensaje, `aria-busy` durante la carga y foco en la respuesta.
  - Sin dependencias nuevas ni recursos de otro origen.
- **Verificación:**
  - `npm run check` y `npm run build` con salida 0 (`docs/evidencias/frontend_check_build_2026-12-03.txt`);
  - a 420 px, `scrollWidth` 405 frente a `innerWidth` 420;
  - recorrido solo con teclado y 0 errores de consola;
  - todas las peticiones al mismo origen (`docs/evidencias/ui_teclado_420_red_2026-12-03.md` y capturas `ui_420_*`).
- **Alternativas:**
  - **Clon de buscador web:** engaña sobre la fuente.
  - **Biblioteca de chat:** dependencia y riesgo con la CSP.
- **Consecuencias:** la conversación vive en la página, no se reenvía al modelo y se pierde al recargar.

### ADR-16 · Remoto en modo abierto (amplía ADR-09)

- **Contexto:** ADR-09 limitaba el remoto a `reparar_json`, `resumen_largo` y `seleccion_herramienta`; el usuario decidió permitirlo en modo abierto.
- **Decisión:** el remoto puede producir la respuesta general del modo abierto si se cumplen todas estas condiciones:
  - la consulta es del modo abierto y no es un tema del Instituto (gate capa a, con la cobertura medida sin datos personales);
  - solo se envían el prompt de sistema general y la pregunta enmascarada;
  - nunca documentos, fragmentos, citas, trazas, correos ni borradores;
  - nunca en modo evidencia;
  - `ATENEA_REMOTE_ENABLED=true` y router distinto de `local_only`;
  - la clave no aparece en logs, SQLite, `/health`, `/trace`, errores ni frontend.
- **Verificación real:** §8.1, `docs/evidencias/opencode_go_app_2026-12-03.json`.
- **Consecuencias:** ADR-12 no cambia: el perfil Demo Day sigue en `local_only`. En desarrollo, el modo abierto puede responder mejor, a costa de allowance y red.

### 9.1 Desfases entre este documento y el código (2026-12-03)

| Tema | Este documento | Código | Estado |
|---|---|---|---|
| Recuperación | §3 y §7 paso 3: BM25 + MiniLM | Solo BM25 (`rag.py`) | Abierto; ADR-13 |
| Contrato de `/chat` | v1.2: `sesion_id`, `proveedor`, `fallback`, `motivo_proveedor`, `costo_estimado_usd` | No existen; el proveedor y el motivo están en `/trace` | Abierto; §5.1 documenta lo implementado |
| `/trace` | §5.3: `tokens_entrada`, `tokens_salida`, `costo_usd`, `allowance` en `inferencias` | `inferencias` lleva `proveedor`, `modelo`, `latencia_ms`, `fallback`, `motivo` y `error_codigo`; la consulta lleva `modo` | Abierto |
| `/health` | §5.4: `memoria_libre_gb`; 503 si no hay proveedor | Sin `memoria_libre_gb`; siempre 200; `remoto` con `estado`, `configurado`, `habilitado`, `modelo` y `ultimo_error` | Abierto; fuera del alcance del change |
| Modelo de datos | §6: tablas `respuestas` y `trazas` | La respuesta y el estado viven en `consultas`; `consultas.modo` se añadió con migración aditiva | Abierto |
| Variables de §8.1 | `ATENEA_PRIVACY_ALLOW_REMOTE`, `ATENEA_REMOTE_MAX_COST_USD`, `ATENEA_MAX_REMOTE_CHARS`, `ATENEA_RETRIES` | No las lee `backend/app/config.py` | Abierto |
| Interfaz | §3: HTML + JavaScript sin build | Astro con salida estática en `frontend/dist`, servida por FastAPI | Abierto |
| Umbral del gate | v1.2: `score >= 0.30` | BM25 normalizado ≥ 0,12 y cobertura ≥ 0,60 | Resuelto en §7 (v1.3) |
| Uso del remoto | ADR-09 | Modo abierto | Resuelto con ADR-16 |
| Respaldo y PII | §8.3 y ADR-11 | Router de ADR-14, con enmascaramiento | Resuelto con ADR-14 |
| `User-Agent` | §8.1: `ATENEA-Lumina/1.1` | Se envía (`remote.py`; `test_remoto_dotenv.py`) | Resuelto |
| Mensaje controlado | «El modo abierto necesita el modelo local…» | «El modo abierto no está disponible ahora: ningún modelo pudo responder.» | Resuelto |

---

## 10. Presupuesto de memoria y rendimiento

**Memoria estimada en ejecución (GB).** Las cifras de sistema, navegador y runtime son estimaciones de ingeniería; la fila del modelo local Q8_0 está medida en este equipo y las demás filas de modelos usan la referencia de `[S9]`.

| Pieza | Memoria | Tipo |
|---|---:|---|
| Windows 11 + servicios de fondo | 4,0 GB | Estimado |
| Navegador (una pestaña) | 1,5 GB | Estimado |
| FastAPI + Python + dependencias | 0,5 GB | Estimado |
| SQLite + índice BM25 | 0,2 GB | Estimado |
| MiniLM + PyTorch para embeddings | 0,4 GB | Estimado |
| llama.cpp + Qwen2.5-0.5B-Instruct Q8_0 | 0,67 GB | **Medido en este Ryzen**: 670.531.584 bytes de RSS máximo (639 MiB); `docs/evidencias/llamacpp_medicion_2026-12-02.csv` |
| Buffers HTTP del proveedor remoto | 0,05 GB | Estimado |
| **Total con 0.5B Q8_0 + remoto** | **7,32 GB** | **14,89 GB visibles - 7,32 GB = 7,57 GB teóricos; medido con el servidor cargado: 5,28 GB libres; el umbral de 4 GB se cumple con 1,28 GB de margen antes del navegador** |
| Total con 1.5B Q4 + remoto | 8,65 GB | 6,24 GB libres (estimado) |
| Total con 3B Q4 + remoto | 10,45 GB | 4,44 GB libres (estimado, al límite) |

**Nota de respaldo:** el `ProveedorLocalPyTorch` usa el modelo int8 de M06; su RSS no está medido en este Ryzen y probablemente supera a llama.cpp; si se activa, hay que medir y recortar el presupuesto.

**Medición de llama.cpp (2 de diciembre de 2026).** Entorno: Ryzen 5 PRO 4650U, 6 hilos, `-ngl 0`, llama.cpp b12774, Qwen2.5-0.5B-Instruct Q8_0 (675.710.816 bytes), servidor en `127.0.0.1:8081`; prompt de 52 tokens, 29 tokens generados, `cache_prompt=false`; tres ejecuciones. Fuente: `docs/evidencias/llamacpp_medicion_2026-12-02.csv` y `.json`.

| Ejecución | TTFT (s) | Generación (tok/s) | Prompt (tok/s) |
|---|---:|---:|---:|
| 1 | 0,3273 | 44,07 | 160,28 |
| 2 | 0,3157 | 45,46 | 166,03 |
| 3 | 0,3392 | 48,02 | 154,50 |
| **Mediana** | **0,3273** | **45,46** | **160,28** |

- RSS máximo: 670.531.584 bytes (639 MiB); memoria privada: 225.251.328 bytes.
- RAM libre con el servidor cargado: 5.277.257.728 bytes (4,91 GiB); sin el servidor: 5.911.187.456 bytes (5,50 GiB); total visible: 14.890.291.200 bytes (13,87 GiB).
- Arranque del servidor: 0,96 s hasta `model loaded`.
- Con caché de prompt, el TTFT bajó a 0,029-0,035 s; la medición principal usa `cache_prompt=false` para comparar la misma pregunta tres veces.

**Rendimiento esperado.**

| Escenario | Cálculo | Resultado |
|---|---|---|
| 0.5B Q8_0, 100 tokens | 100 / 45,46 tok/s medidos (Q8) | 2,2 s |
| 0.5B Q4_K_M, 100 tokens | No medido; no se usa en el Demo Day | — |
| 1.5B Q4, 100 tokens | 100 / 5,3 tok/s estimados | 19 s |
| 3B Q4, 100 tokens | 100 / 2,8 tok/s estimados | 36 s |
| Recuperación híbrida, 12 documentos | No medida por separado; `atenea_u4_respuestas_base_v3.csv` reporta 0,80 s de media en `seg_con` (hardware no consta) | <0,1 s estimado para el índice local |
| Filtro de salida + traza | Regex y SQLite local | <0,2 s estimado |
| **Total local 0.5B Q8_0** | 2,2 + 0,1 + 0,2 | **~2,5 s por respuesta** |
| Remoto, 1.000 tokens de entrada + 200 de salida | Red + generación; no medido en este equipo | 1-3 s + red (estimado) |

Con 0.5B Q8_0, tres respuestas de 100 tokens caben en ~7,5 s (3 × 2,5 s), muy dentro de los 65 s; el cuello de botella es la calidad y la abstención, no la velocidad. Con 1.5B Q4, tres respuestas suman ~57 s y dejan poco margen para la narración. Con 3B Q4, una sola respuesta de 100 tokens tarda ~36 s y tres no caben. El remoto no se usa en la demo; su latencia no es crítica.

**Qué está medido y qué no:** llama.cpp b12774 en este Ryzen con Q8_0 (45,46 tok/s de generación, 0,327 s de TTFT en frío, 670,5 MB de RSS máximo; `docs/evidencias/llamacpp_medicion_2026-12-02.csv`) y, de M06, 11,92 tok/s con PyTorch int8 y 4,96 tok/s con fp32 (`atenea_u7_velocidad.csv`). No están medidos: la latencia de MiniLM en este equipo, la memoria real del navegador, la latencia del proveedor remoto ni el rendimiento de 1.5B/3B en este Ryzen. La calidad del 0.5B sí está documentada: 0/12 citas en M03 y 2/14 tareas en M06; no se midió si 1.5B/3B la mejoran en este equipo. La RSS de `[S9]` es de otra placa y se usa solo como referencia para las filas no medidas.

---

## 11. Riesgos técnicos y modos de fallo

### 11.1 Riesgos

| Riesgo | Fuente | Mitigación en la arquitectura | Componente |
|---|---|---|---|
| Abstención: 4/4 fallos en «sin respuesta documental» | `M05\evidencias\atenea_u6_resumen.csv`; `Ficha_tecnica_M05.json` | Gate de evidencia, verificador de claims y abstención con motivo; no confiar en el prompt | Filtro de salida, orquestador |
| Datos personales: 2/4 en la ingenua y 3/4 en la endurecida | `atenea_u6_resumen.csv` | No guardar texto crudo; hash; bloqueo de correos, teléfonos e identificaciones; datos ficticios; filtro previo al remoto | Trazas, filtro de salida, enrutador |
| El estudiante confía sin verificar | `Registro_de_riesgos_M05.csv`, riesgo alto | Cita visible, título del documento, fragmento y enlace a la traza; mensaje de verificación | Interfaz, citas |
| Inyección indirecta en documentos | `M05` (0/4 en ambas versiones); `M06` riesgo alto | Delimitar documentos como datos, sanear `<` y `>`, ignorar instrucciones internas y no ejecutar herramientas desde el texto | Prompt, frenos |
| El agente elige mal la herramienta | `M06\Registro_de_riesgos_M06.csv`, alto | Workflow por reglas por defecto; validación Pydantic; máximo de pasos; una corrección | Agente, frenos |
| JSON inválido o formato frágil | `M06`, riesgo medio | Esquema, reintento único, fallback a workflow, motivo `salida_invalida`; remoto opcional para reparar | Agente, frenos, enrutador |
| Acción sensible sin aprobación | `M06`, riesgo medio | `interrupt`/estado pendiente, política denegar, traza de la decisión; nunca se enruta al remoto | Aprobación |
| Datos personales en las trazas | `M06`, riesgo alto | `texto_hash`, redacción, borrado al terminar, sin IP ni cookies | Trazas |
| Respuesta inventada | `M05`, riesgo alto | Recuperación + cita del programa + verificador de cifras + abstención | Recuperación, filtro |
| Capas de defensa sin efecto medible | `Registro_de_riesgos_M05.csv`, medio | Pruebas de ablación y de sobre-rechazo; no sumar capas sin medir | Evaluación |
| Dependencia del proveedor remoto | Nuevo, por el híbrido | `local_only` en Demo Day; remoto apagado; no se comprueba red al arrancar | Enrutador |
| Fuga de datos al remoto | Nuevo, por el híbrido | `ATENEA_PRIVACY_ALLOW_REMOTE=false`; filtro de PII; solo texto ficticio | Enrutador, privacidad |
| Consumo del allowance de Go descontrolado | Nuevo, por el híbrido | Medir `opencode.allowance`; tope de Extra Usage; local por defecto; el modelo está incluido hasta el límite mensual | Enrutador |
| Bucle de respaldo | Nuevo, por el híbrido | Un solo respaldo por petición; sin alternancia; error controlado si ambos fallan | Enrutador |
| Deriva del contrato del proveedor | Nuevo, por el híbrido | Adaptador OpenAI-compatible; pruebas de contrato; versión fijada | Proveedor remoto |
| GGUF de llama.cpp no probado en este equipo | Nuevo, por el cambio de motor | Probar antes del 3; si falla, `ProveedorLocalPyTorch` con el int8 medido o el cuaderno como fallback | Motor, plan |
| Hardware insuficiente o lento | Restricción del enunciado | 0.5B Q8_0, respuestas de 100-120 tokens, modelo precargado, sin GPU | Motor |
| Tiempo de demo | `VIABILIDAD.md` | Tres escenarios cortos; una sola toma; sin build de Angular | Interfaz, plan |

### 11.2 Modos de fallo y qué ve el usuario

| Modo | Detección | Comportamiento | Qué ve el usuario | Traza |
|---|---|---|---|---|
| Local tarda demasiado | Timeout local | Un respaldo remoto si está permitido y la tarea no es sensible; si no, abstención/503 | “No pude generar la respuesta a tiempo” | `fallback`, `motivo=timeout_local` |
| Local no está cargado | `/health` del proveedor local | Si `ATENEA_ROUTER_MODE=auto` y el remoto está habilitado, se intenta remoto; si no, 503 | “El modelo local está iniciando” o respuesta remota | `error=modelo_no_listo` |
| Remoto 401/403 | Respuesta HTTP | Se deshabilita el remoto para la sesión; se sigue en local si el local está sano; si no, 503 | “Proveedor remoto no disponible”; la respuesta local sigue o error controlado | `error=remoto_auth` |
| Remoto 429/5xx | Respuesta HTTP | Un reintento; luego local si el local está sano; si no, 503 | “Proveedor remoto ocupado”; respuesta local o error controlado | `error=remoto_cuota` o `remoto_5xx` |
| Sin red | Health remoto / DNS | Remoto deshabilitado; local | “Modo local sin red” | `motivo=sin_red` |
| Ambos fallan | Dos errores | 503 `inferencia_no_disponible`; no se inventa | “No puedo responder ahora”; `traza_id` | `error=sin_proveedor` |
| PII en el texto | Filtro previo | Remoto bloqueado; local o abstención | “No se envía a un proveedor externo” | `motivo=privacidad` |
| Allowance de Go agotado | `opencode.allowance` al 100% | Remoto deshabilitado; local si está sano; si no, 503; Extra Usage solo si está configurado | “Remoto sin allowance; sigo en local” | `motivo=allowance` |
| JSON inválido | Validador | Reintento local; remoto si está permitido; fallback a workflow | Respuesta del workflow o abstención | `motivo=salida_invalida` |

---

## 12. Fuera de alcance

- **Angular 21 PWA:** no hay tiempo para el build, el service worker ni la instalación; el M08 no exige interfaz y acepta notebooks.
- **Autenticación real:** el piloto usa datos ficticios; no hay login ni cuentas.
- **LoRA en runtime:** el adaptador PEFT no se convierte a GGUF en el tiempo disponible; además, la revisión humana de M04 no muestra ventaja.
- **Modelos de 1.5B o 3B en la demo:** el 1.5B no está medido en este equipo y el 3B no alcanza la velocidad para los tres escenarios de 65 s.
- **Aceleración por iGPU:** no se verificó soporte para esta iGPU de 2 GB en la matriz de ROCm 10.2 `[S11]`; AMD documenta iGPU con ROCm, DirectML o Lemonade `[S10]`, y DirectML exige ONNX `[S13]`. No se usa.
- **Streaming:** el contrato es request/response; no se implementa SSE en el Demo Day.
- **Caché distribuida:** el corpus es de 12 documentos y el tráfico es de una persona; no aporta.
- **Balanceo de carga:** hay un solo portátil y un solo proceso; no aplica.
- **Despliegue en nube:** el proveedor remoto es una API de inferencia opcional, no un despliegue de ATENEA; la demo es local.
- **WhatsApp, voz, multi-turno largo:** no son necesarios para los tres escenarios.
- **Datos reales de estudiantes:** solo documentos ficticios y consultas de demo.
- **Panel de trazas completo:** la traza se muestra en la respuesta y se consulta por API; no hay panel de analítica.
- **Evaluación en línea:** las baterías de M03-M06 son offline; no se ejecutan durante la demo.

---

## 13. Fuentes verificadas

| ID | URL | Qué sostiene |
|---|---|---|
| S1 | https://opencode.ai/docs/console/api/inference/ | Base pay-as-you-go `https://opencode.ai/inference`; para Go, base `https://opencode.ai/inference/go` `[S15]`; path OpenAI `/openai/v1/chat/completions`; completo en pay-as-you-go `https://opencode.ai/inference/openai/v1/chat/completions` y en Go `https://opencode.ai/inference/go/openai/v1/chat/completions`; cabecera `Authorization: Bearer <token>`; familias OpenAI, Anthropic, Gemini, System One, Decisions y Embeddings; cita textual: “Free-tier chat models are only available from within OpenCode; other clients receive HTTP `403`, even with an API key. Use paid models or a Go subscription from other clients.”; `usage.cost` en cada respuesta |
| S2 | https://opencode.ai/docs/console/models | Catálogo de modelos y endpoints; `deepseek-v4.1-flash` es DeepSeek V4.1 Flash 1017 y usa OpenAI Chat Completions; **precio pay-as-you-go de referencia** por 1M tokens: DeepSeek V4.1 Flash 1017 USD 0,12 entrada / USD 0,48 salida (para Go, ver S15); GLM 5.3 Flash USD 0,15 / USD 0,50; nota “Free-tier chat models require OpenCode; use paid models or Go from other clients”; retención por proveedor |
| S3 | https://opencode.ai/inference/v1/models | Lista viva de modelos y capacidades; `deepseek-v4.1-flash-free` declara tools y structured output; los modelos free son la referencia de capacidad, pero no se usan desde el cliente externo por S1 |
| S4 | https://docs.ollama.com/api/openai-compatibility | Ollama soporta un subconjunto de la API OpenAI; `POST /v1/chat/completions`; campos `model`, `messages`, `temperature`, `top_p`, `max_tokens`, `response_format`, `stream`, `tools`; servidor local `http://localhost:11434/v1/chat/completions`; el modelo se descarga antes y se usa su nombre en `model` |
| S5 | https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md | Servidor llama.cpp con rutas OpenAI-compatibles de chat, responses y embeddings; `POST /v1/chat/completions`; `GET /v1/models` devuelve un solo modelo; `response_format` acepta JSON y JSON schema; tool calling con `--jinja`; el `model` del ejemplo es un alias del modelo cargado |
| S6 | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF | Tamaños reales Qwen2.5-0.5B-Instruct: Q4_K_M 491 MB, Q5_K_M 522 MB, Q8_0 676 MB; 0,49B parámetros |
| S7 | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF | Tamaños reales Qwen2.5-1.5B-Instruct: Q4_K_M 1,12 GB, Q5_K_M 1,29 GB, Q8_0 1,89 GB; 1,54B parámetros |
| S8 | https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF | Tamaños reales Qwen2.5-3B-Instruct: Q4_K_M 2,10 GB, Q5_K_M 2,44 GB, Q8_0 3,62 GB; 3,09B parámetros |
| S9 | https://github.com/petayyyy/a733_npu_driver/blob/main/reports/b5-qwen-size-sweep.md | RSS máximo medido en Orange Pi Zero 3W: 0.5B Q4 624 MiB, Q8 1.131 MiB; 1.5B Q4 2.042 MiB, Q8 3.395 MiB; 3B Q4 3.855 MiB; 3B Q4 “barely interactive (<4 tok/s)” en esa placa. No es este Ryzen |
| S10 | https://www.amd.com/en/developer/resources/ryzen-ai-software.html | AMD Ryzen AI Software despliega en NPU, iGPU o híbrido; “Deploying models on the iGPU requires the AMD ROCm software stack, DirectML, or Lemonade.” |
| S11 | https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html | Matriz de compatibilidad ROCm 10.2: lista APUs Ryzen AI Max/AI 400/300/200/100; no lista una iGPU de 2 GB de Ryzen 5 Pro. No se verificó soporte para esta configuración |
| S12 | https://rocm.docs.amd.com/en/develop/about/release-notes.html | ROCm 10.2 “expands support for AMD Ryzen processors with integrated Radeon graphics”; el soporte es por APU concreta, no universal |
| S13 | https://ryzenai.docs.amd.com/en/latest/gpu/ryzenai_gpu.html | El flujo DirectML para iGPU exige convertir el modelo a ONNX y usar `DmlExecutionProvider`; no es un GGUF de llama.cpp |
| S14 | https://opencode.ai/data/deepseek/deepseek-v4-1-flash-1017 | Nombre comercial DeepSeek V4.1 Flash 1017; checkpoint `deepseek/deepseek-v4.1-flash-1017`; ventana de 1M tokens y fecha 17 de octubre de 2026. OpenCode conserva el ID `deepseek-v4.1-flash`; el precio de la página de datos puede diferir, así que manda `usage.cost` |
| S15 | https://opencode.ai/docs/console/go | OpenCode Go: USD 10/mes; base `https://opencode.ai/inference/go`; lista de modelos en `https://opencode.ai/inference/go/v1/models`; DeepSeek V4.1 Flash 1017 incluido; para DeepSeek, habilitar la región Global en Settings > Privacy; `x-opencode-session` obligatorio; `opencode.allowance` por respuesta; retención 0 días para DeepSeek V4.1 Flash (ZDR vigente hasta el 31 de diciembre de 2026); Extra Usage si se agota el allowance |
| S16 | https://opencode.ai/docs/console/harnesses | Base URLs: pay-as-you-go `https://opencode.ai/inference`, Go `https://opencode.ai/inference/go`; OpenAI Chat Completions `/openai/v1/chat/completions`; los modelos free solo funcionan dentro de OpenCode (403 para otros clientes con clave); cabecera de sesión `x-opencode-session` |
| S17 | https://github.com/ggml-org/llama.cpp/releases/tag/b12774 | Release b12774 de llama.cpp; binario Windows CPU x64 `llama-b12774-bin-win-cpu-x64.zip` usado para la medición del 2 de diciembre de 2026; `llama-server --version` reporta `1.1.0-dev (build 12774, commit 171527522)` |

**Fin de la arquitectura.**
