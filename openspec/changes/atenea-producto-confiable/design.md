# Design · atenea-producto-confiable

## Context

La motivación, las decisiones del usuario y el estado verificado están en `proposal.md`. Este documento describe cómo cumplir los cinco specs sin romper lo que ya funciona.

**Lo que existe hoy** (leído el 2026-12-03):

| Pieza | Archivo | Comportamiento relevante |
|---|---|---|
| Orquestador | `backend\app\flujo.py` | validar → enrutar → recuperar → gate → redactar → filtro de salida (solo números) → citar → traza. En modo abierto: remoto → local → mensaje controlado (`_responder_abierto`) |
| Recuperación y gate | `backend\app\rag.py` | BM25Okapi, raíces de 6 letras, filtro por estado y gate de 3 capas: (a) BM25 normalizado ≥ 0,12 y cobertura ≥ 0,60; (b) ausencia declarada; (c) cifra o costo sin soporte |
| Modelo local | `backend\app\llm.py` | llama.cpp OpenAI-compatible; descarta salidas vacías o de más de 700 caracteres y quita referencias `[Dxx]`. No lee `finish_reason` |
| Remoto | `backend\app\remote.py` (150 líneas) | OpenCode Go, un intento, códigos de error, bloqueo tras 401/403; oculta correo y teléfono; sin `User-Agent` propio |
| Datos personales | `backend\app\db.py`, `redactar_pii` | Solo correo y teléfono |
| Configuración | `backend\app\config.py` | Precedencia proceso > `backend\.env` > valor por defecto; clave en `Secreto` |
| Intenciones por reglas | `backend\app\tools.py` | saludo, capacidades, agradecimiento, despedida, conversación, correo y cálculo; sin «¿qué puedo preguntar?» |
| Interfaz | `frontend\src\` (Astro 7.4.14, TypeScript 5.9.3) | Siete componentes: `Aprobacion`, `BarraEstado`, `Cita`, `Consulta`, `Escenarios`, `Respuesta` y `Traza` |
| Pruebas | `backend\tests\` | 81 tests; el remoto solo contra un servidor falso |
| Arranque | `backend\scripts\arrancar_demo.ps1` | llama-server con `-c 4096`; `-SoloLocal` fuerza `local_only` |

**Desfases con `docs\ARQUITECTURA.md`.** Los documentos no se editan en este change hasta la tarea 11.1.

| Tema | ARQUITECTURA.md | Código o decisión | Resolución |
|---|---|---|---|
| Campo `modo` de `/chat` | §5.1: `workflow` o `agente` | `evidencia` o `abierto` (`schemas.py`) | Manda el código; se documenta |
| Umbral del gate | §7 paso 5 y ADR-05: `score >= 0.30` (coseno MiniLM de M03) | BM25 normalizado ≥ 0,12 y cobertura ≥ 0,60 | ADR-13: se recalibra solo con `calibracion` y se mide en el núcleo |
| Uso del remoto | ADR-09: solo `reparar_json`, `resumen_largo` y `seleccion_herramienta` | Decisión del usuario: también en modo abierto | **ADR-16 amplía ADR-09** (D11) |
| Respaldo | §8.3: el local falla → el remoto una vez | `auto`: local → remoto según presupuesto y señales; `remote_only`: solo remoto | ADR-14 (D10) |
| Datos personales | ADR-11 y §8.4: si hay PII, se bloquea el remoto | Decisión del usuario: enmascarar y enviar | **Enmienda de ADR-11** en ADR-14 (D10) |
| Recuperación | §7 paso 3 y AGENTS.md §6: BM25 + MiniLM | Solo BM25 (`rag.py`) | ADR-13: BM25 hasta que una comparación sobre el núcleo diga otra cosa |
| `User-Agent` | §8.1: `ATENEA-Lumina/1.1` | No se envía | Tarea 6.5 |
| `/health` | §5.4: `memoria_libre_gb`; 503 si no hay proveedor | No existe; siempre 200 | Fuera de alcance; se documenta como desfase |
| Mensaje controlado | Texto actual: «El modo abierto necesita el modelo local; ahora no está disponible.» | Es falso con `remote_only` | Texto neutral (spec `modo-abierto`) |

## Goals / Non-Goals

**Goals:**
- Cita verificable, `fuentes[]` coherente y filtro de fechas y documentos, sin romper a los clientes actuales salvo el texto del mensaje controlado.
- Router de dos modelos decidido por reglas medibles y visible en la traza.
- Medir con un núcleo fijo amplio antes de tocar umbrales o métodos.
- Prueba real del remoto como única puerta para declararlo verificado.
- Interfaz Astro rediseñada sin dependencias nuevas.

**Non-Goals:**
- Multi-turno.
- Embeddings, reranking o un índice nuevo.
- Streaming.
- Cuentas de usuario.
- Persistir trazas más allá de la demo.
- `/health` con memoria del sistema.
- Sustituir llama.cpp.
- Detección de nombres con modelos de NER: se usa una heurística (D9).

## Decisions

### D1. Vista C4 de contexto

```mermaid
flowchart LR
  U["Estudiante u operador<br/>(navegador local)"] -->|HTTP 127.0.0.1| A["ATENEA Lumina<br/>(un proceso FastAPI)"]
  A -->|lee| C["Corpus D01-D12<br/>backend/data/corpus.json"]
  A -->|OpenAI-compatible, local| L["llama.cpp<br/>Qwen2.5-0.5B Q8_0, :9931"]
  A -.->|"solo modo abierto, pregunta enmascarada, HTTPS"| R["OpenCode Go<br/>deepseek-v4.1-flash"]
  E["Evaluador"] -->|lee| T["Trazas SQLite<br/>y docs/evidencias"]
```

La línea punteada es el único flujo que sale del equipo. Con `local_only` (perfil Demo Day, `arrancar_demo.ps1 -SoloLocal`) no existe.

### D2. Vista C4 de contenedores

```mermaid
flowchart TB
  subgraph Equipo local
    N["Navegador<br/>HTML + JS estático de Astro (frontend/dist)"]
    subgraph Proceso FastAPI
      API["API: /chat /aprobar /trace /health<br/>main.py + schemas.py"]
      ORQ["Orquestador por reglas<br/>flujo.py + tools.py"]
      RAG["Recuperación BM25 + filtro + gate<br/>rag.py"]
      VER["Verificador de cita y filtro de salida (D4)"]
      RT["Router de modelos (D6)<br/>presupuesto + señales de calidad"]
      PII["Enmascarador de datos personales (D9)"]
      PL["Proveedor local<br/>llm.py"]
      PR["Proveedor remoto<br/>remote.py"]
      DB[("SQLite WAL<br/>trazas sin texto crudo")]
    end
    LL["llama-server :9931"]
    EV["Comando de evaluación (D5)<br/>backend/scripts"]
  end
  OG["OpenCode Go (internet)"]
  N --> API --> ORQ
  ORQ --> RAG --> VER
  ORQ -->|"solo modo abierto sin evidencia"| RT
  RT --> PL --> LL
  RT -.-> PII -.-> PR -.-> OG
  ORQ --> DB
  EV --> RAG
  EV --> VER
```

**Responsabilidad de cada contenedor:**
- **Navegador:** pinta. No decide citas, abstención ni aprobación.
- **Router:** decide qué proveedor intentar y en qué orden, y valida cada salida con las señales de D7.
- **Enmascarador:** actúa antes de construir el cuerpo remoto y antes de escribir en SQLite.
- **Modo evidencia:** no pasa por el router; usa el proveedor local o el extractivo.

### D3. Flujo de una consulta con evidencia

```mermaid
sequenceDiagram
  participant UI as Interfaz
  participant API as /chat
  participant O as Orquestador
  participant R as Recuperación
  participant V as Verificador
  participant L as Local
  participant DB as SQLite
  UI->>API: mensaje, modo=evidencia
  API->>O: validar (1-500, modo)
  O->>DB: consulta(texto_hash, modo), paso validar
  O->>O: enrutar por reglas (cortesía, sugerencias, correo, cálculo, consulta)
  O->>R: buscar(pregunta sin saludo), k=4, filtro por estado
  R-->>O: [doc_id, fragmento_id, titulo, texto, score, posición]
  O->>R: gate (a, b, c)
  alt gate se abstiene
    O->>DB: paso gate_capa_x, abstenerse
    O-->>UI: abstención, citas=[], fuentes=[], sin inferencia
  else evidencia suficiente
    O->>V: verificar cita del fragmento top (existe en el corpus, documento citable)
    alt cita no verificada
      O->>DB: paso verificar_cita (rechazada), abstenerse
      O-->>UI: abstención con cita_no_verificada, fuentes=[], sin inferencia
    else cita verificada
      O->>DB: paso verificar_cita (ok)
      O->>R: frase extractiva del fragmento top
      O->>L: reescribir frase (o extractivo si no hay modelo)
      L-->>O: texto
      O->>V: filtro de salida (cifras, meses, años, títulos de otros documentos)
      alt dato no soportado
        O-->>UI: abstención con dato_no_soportado, fuentes=[]
      else pasa
        O->>DB: cita (la escribe el programa), pasos filtro_salida y citar
        O-->>UI: respuesta, citas=[top], fuentes=[vigentes con score>0, top citada=true]
      end
    end
  end
```

**Orden:** el verificador de cita se ejecuta antes de redactar, como hace `flujo._consultar`, para que un fragmento no verificado no llegue al modelo ni a la respuesta; el filtro de salida se ejecuta después de redactar.

### D4. Verificador de cita y filtro de salida

- **Cita.**
  - **Qué se compara:** el par `doc_id`/`fragmento_id` se busca en un diccionario construido al cargar el corpus, y el estado del documento se compara con la lista de excluidos de `config.py`.
  - **Por qué se verifica:** protege de regresiones (un índice distinto, un corpus editado) y hace medible «citas inválidas».
- **Salida en modo evidencia:** todo elemento de la respuesta debe estar en el cuerpo del fragmento citado. Se comparan:
  - números, también escritos en palabras;
  - meses (`enero` a `diciembre`) y años de cuatro cifras;
  - menciones `D\d{2}` y títulos de documentos distintos del citado.
- **Alternativa descartada:** que el modelo se autoverifique. No es determinista y el 0,5B ya falló en citas (0/12, `docs\PRUEBAS.md`).

### D5. Conjunto de evaluación y comando

**Archivo `backend\data\evaluacion.json`**, separado de `corpus.json`. Campos de cabecera: `version_nucleo` y `hash_nucleo`. Tiene tres secciones disjuntas:

| Sección | Uso | Contenido | Tamaño |
|---|---|---|---|
| `calibracion` | Calibrar umbrales del gate | P01-P12 de `corpus.json`, con etiquetas añadidas | 12 (fijo) |
| `nucleo_fijo` | Métricas oficiales, comparables entre ejecuciones | Preguntas congeladas y versionadas | ≥ 20 respondibles + ≥ 10 no respondibles (documentales), más las generales que se añadan |
| `banco_abierto` | Casos nuevos y límite; seguimiento | Crece sin límite; puede tener preguntas sin etiquetar | sin límite |

- **Campos de cada pregunta:** `id`, `q`, `tipo` (`documental` o `general`), `respondible`, `doc_esperado`, `fragmento_esperado` y `nota`.
- **Por qué 20 + 10:**
  - El corpus tiene 17 fragmentos buscables (24 menos los 7 excluidos por estado, `app.rag.Indice`). 20 respondibles permiten al menos una pregunta por fragmento buscable que tenga un dato preguntable, y repetir los más consultados.
  - Con 20, cada pregunta mueve la cobertura 5 puntos; con 10 no respondibles, cada fallo de abstención mueve la métrica 10 puntos. Es una resolución suficiente para ver regresiones de una sola pregunta.
  - Es un mínimo, no un tope.
- **Por qué `calibracion` queda aparte:** tu decisión dice que el banco abierto no calibra umbrales, pero si se calibraran con el núcleo, la métrica oficial estaría sobreajustada. Por eso hay una tercera sección. Es una resolución de diseño, no una cuarta capa de evaluación.
- **Versionado:**
  - el comando calcula el hash del núcleo;
  - si el hash no coincide con `hash_nucleo` y la versión no cambió, falla;
  - un núcleo nuevo exige subir `version_nucleo`, y las métricas de versiones distintas no se comparan.
- **Métricas oficiales** (núcleo, solo documentales):
  - Recall@4 y MRR;
  - precisión de cita (cita igual al fragmento esperado, sobre las respondidas);
  - abstención correcta (no respondibles abstenidas, sobre las no respondibles);
  - afirmaciones no soportadas (respuestas con cifras, fechas o documentos fuera del fragmento, sobre las respondidas).
- **Métricas generales**, reportadas aparte: bloqueo de temas del Instituto, `sin_evidencia=true` y ausencia de citas.
- **Ejecución:** en proceso, sin servidor, extractivo por defecto (determinista); el modo con modelo se registra aparte.
- **Salida:** `docs\evidencias\evaluacion_rag_<fecha>.json` y `.csv`, con versión, hashes, umbrales y `top_k`.

### D6. Router de modelos (solo modo abierto sin evidencia)

```mermaid
flowchart TD
  Q["Consulta en modo abierto que llega a generación<br/>(gate capa a con cobertura 0)"] --> RM{"router_mode"}
  RM -->|local_only| L1["Local"]
  L1 -->|válida| OKL["proveedor=local"]
  L1 -->|"no disponible o rechazada"| MC["Mensaje controlado"]

  RM -->|remote_only| D2{"remoto disponible?"}
  D2 -->|no| MC
  D2 -->|sí| R2["Remoto, 1 intento<br/>pregunta enmascarada"]
  R2 -->|válida| OKR["proveedor=remoto"]
  R2 -->|"error o rechazada"| MC

  RM -->|auto| P{"tokens_entrada + max_salida_local<br/><= ATENEA_LOCAL_PRESUPUESTO_TOKENS?<br/>(sin variable: sí)"}
  P -->|sí| L3["Local"]
  P -->|no| D3{"remoto disponible?"}
  D3 -->|no| L3
  D3 -->|sí| R3["Remoto, 1 intento"]
  L3 -->|válida| OKL
  L3 -->|"rechazada (señal D7) o no disponible"| D4{"remoto disponible<br/>y no intentado?"}
  D4 -->|sí| R3
  D4 -->|no| MC
  R3 -->|válida| OKR
  R3 -->|"error o rechazada"| LV{"hay salida local<br/>válida en esta consulta?"}
  LV -->|sí| OKL
  LV -->|no| MC
```

**Reglas:**
- Cada proveedor se intenta como máximo una vez por consulta.
- El local nunca se llama después del remoto.
- **Rama LV («hay salida local válida»):** con estas reglas, una salida local válida se acepta antes de llegar al remoto, así que en la práctica un fallo remoto en `auto` termina en el mensaje controlado. La rama existe para dejar escrito que nunca se vuelve a llamar al local.
- **Presupuesto excedido sin remoto disponible:** se intenta el local igualmente. Se registra `presupuesto_excedido_sin_remoto` y, si la salida es válida, se acepta.

**Presupuesto de tokens:**
- **Variable:** `ATENEA_LOCAL_PRESUPUESTO_TOKENS` (entero). Es el máximo de tokens de entrada (prompt de sistema más pregunta) más `ATENEA_LLM_MAX_TOKENS` para el que el router intenta primero el local.
- **Sin valor por defecto en el código:** si falta, no hay presupuesto y el local va primero. Ese caso se registra.
- **Límite superior conocido:** el contexto de llama-server, `-c 4096` en `arrancar_demo.ps1`.
- **Valor operativo:** se mide en la tarea 7.1 con latencia y calidad frente al tamaño de entrada, y se registra en `docs\evidencias\`. El operador lo fija en `backend\.env`.
- **Estimación de tokens:** el `POST /tokenize` de llama-server (no verificado en este equipo; la tarea 7.1 lo comprueba). Si no está disponible, se usa una estimación por caracteres marcada `estimado=true` en la traza.

**Observabilidad:**
- un paso `router` con `modo_router`, `tokens_estimados`, `presupuesto`, `metodo_estimacion` y `orden`;
- una fila de `inferencias` por intento, con `motivo` (`presupuesto_local`, `presupuesto_excedido`, `presupuesto_excedido_sin_remoto`, `presupuesto_no_configurado`, `local_rechazado:<señal>`, `remoto_rechazado:<señal>`, `modo_abierto`, `modo_abierto_remoto`) y `error_codigo`.

**Cambio interno:** hoy `auto` intenta primero el remoto (`flujo._responder_abierto`). El orden pasa a local→remoto, y los tests de `test_remoto_dotenv.py` que esperan remoto primero se reescriben con `remote_only` o con un local simulado.

### D7. Señales medibles de calidad

Aplican a toda salida generativa del modo abierto, local o remota.

| Señal | Cómo se mide | Umbral | Origen del umbral |
|---|---|---|---|
| `vacia` | Texto sin contenido tras limpiar | — | código actual |
| `truncada` | `finish_reason == "length"` | — | campo OpenAI-compatible; que llama-server y Go lo envíen está **no verificado** (tarea 6.2) |
| `repetitiva` | Proporción de trigramas de palabras distintos sobre el total | `ATENEA_SENAL_REPETICION_MIN` | **no verificado**; se calibra en la tarea 6.2 con salidas registradas |
| `larga` | Más de 700 caracteres | 700 | `llm.py` y `remote.py` (código actual) |
| `referencia_documento` | Patrón `D\d{2}` o título de un documento del corpus | — | equivale al verificador de cita en modo abierto, donde no debe haber citas |
| `dato_institucional` | Menciona el Instituto o un término exclusivo del corpus junto con una cifra, fecha u horario | — | heurística; se valida con casos de prueba ficticios |
| `no_responde` | Cobertura léxica pregunta-respuesta igual a 0 tras quitar las palabras vacías | 0 | heurística |

**Límites de las señales:**
- Son heurísticas: detectan síntomas, no garantizan ausencia de invención.
- Una salida que las pasa todas puede ser falsa. Ni el local ni el remoto garantizan cero alucinaciones.
- Las métricas generales de D5 y la muestra de la prueba real dan la medida, no las señales.

### D8. Máquina de estados del remoto

```mermaid
stateDiagram-v2
  [*] --> deshabilitado: REMOTE_ENABLED != true o router=local_only
  [*] --> no_configurado: habilitado y falta clave, URL o modelo
  [*] --> ok: habilitado y configurado
  ok --> error: remoto_limite, remoto_error, remoto_timeout o salida rechazada
  error --> ok: siguiente llamada con salida válida
  ok --> bloqueado: remoto_auth (401/403)
  error --> bloqueado: remoto_auth
  bloqueado --> [*]: solo al reiniciar el proceso
  note right of bloqueado
    /health: estado=error, ultimo_error=remoto_auth.
    Con remote_only, toda consulta abierta
    devuelve el mensaje controlado.
  end note
```

**Resultado de una consulta del modo abierto según el router:**

| Router | Remoto disponible | Local disponible | Resultado |
|---|---|---|---|
| `local_only` | (irrelevante) | sí, salida válida | local |
| `local_only` | (irrelevante) | no, o salida rechazada | mensaje controlado |
| `remote_only` | sí, salida válida | (irrelevante) | remoto |
| `remote_only` | no, falla o salida rechazada | (nunca se usa) | mensaje controlado |
| `auto`, dentro del presupuesto | (no se intenta) | sí, salida válida | local |
| `auto`, dentro del presupuesto | sí, salida válida | salida rechazada o no disponible | remoto |
| `auto`, dentro del presupuesto | no, falla o salida rechazada | salida rechazada o no disponible | mensaje controlado |
| `auto`, presupuesto excedido | sí, salida válida | (no se intenta) | remoto |
| `auto`, presupuesto excedido | falla o salida rechazada | (no se intenta después del remoto) | mensaje controlado |
| `auto`, presupuesto excedido | no disponible | sí, salida válida | local (`presupuesto_excedido_sin_remoto`) |

### D9. Enmascaramiento de datos personales

Se amplía `redactar_pii` (`backend\app\db.py`) y se usa en dos puntos:
- antes de construir el cuerpo de la petición remota;
- antes de escribir en SQLite, como ya ocurre hoy.

| Dato | Marcador | Detección | Fiabilidad |
|---|---|---|---|
| Correo | `[correo]` | patrón actual | alta |
| Teléfono | `[telefono]` | patrón actual (`\+?\d[\d\s\-]{7,}\d`) | alta para formatos colombianos con espacios o guiones |
| Número de documento | `[documento]` | palabra clave (cédula, CC, TI, pasaporte, documento) seguida de 5 a 12 dígitos, o 8 a 10 dígitos seguidos | media; puede solaparse con teléfonos, y el marcador más específico gana |
| Dirección | `[direccion]` | Calle, Carrera, Cra, Avenida, Av, Diagonal, Transversal o Kr, seguida de número y `#` o `No.` | media |
| Nombre propio | `[nombre]` | tras «me llamo», «soy», «mi nombre es» o «de parte de»: una o más palabras con mayúscula inicial | baja; mejor esfuerzo, sin NER |

**Consecuencias:**
- Se gana utilidad: la pregunta llega al remoto aunque mencione datos personales.
- Se acepta que el remoto recibe una versión enmascarada y que un nombre no detectado puede pasar.
- No se promete anonimato.
- Las pruebas usan solo datos ficticios (dominio `ejemplo.test`, números inventados).

**Interacción con otras reglas (hallada al implementar):**
- El bloqueo de temas del Instituto en modo abierto (D5) se calcula sobre la pregunta sin datos personales ni las palabras que los presentan (`db.sin_datos_personales`): «mi número es [telefono]» o «[documento]» no convierten una pregunta general en un tema del corpus.
- Un mensaje con la palabra «correo» o con una dirección de correo va antes, por la regla de escenario 2 (`tools.enrutar`), a `redactar_correo` con aprobación humana: no llega al remoto. El marcador `[correo]` sigue protegiendo SQLite y la traza.

### D10. ADR-14 · Router: cliente interno, política de dos modelos y datos personales (enmienda ADR-11)

- **Contexto:**
  - `remote.py` es un cliente OpenAI-compatible de 150 líneas con la biblioteca estándar.
  - ADR-10 descartó LiteLLM por ser otra dependencia y otra capa.
  - ADR-11 exigía bloquear el remoto ante datos personales.
  - El usuario decidió (2026-12-03): `auto` con dos modelos por tokens y calidad, `remote_only` sin local, y enmascarar en vez de bloquear.
- **Decisión:**
  - cliente interno;
  - router con la tabla de D8 y las señales de D7;
  - enmascaramiento de D9 antes del envío;
  - un intento por proveedor;
  - bloqueo tras `remoto_auth`.
- **Enmienda de ADR-11:**
  - el remoto ya no se bloquea por datos personales: se enmascaran y se envía la pregunta;
  - se conserva la prohibición de enviar trazas, aprobaciones, documentos y prompts internos.
- **Si alguien pide «proxy»:** preguntar si se refiere al router interno (este) o a una fachada OpenAI-compatible para otros clientes. La segunda es otro alcance.
- **Alternativas:**
  - **LiteLLM:** más dependencias y más superficie para la clave, sin beneficio con dos proveedores.
  - **Proxy externo:** otro servicio en una demo offline.
  - **Respaldo ciego remoto→local:** es la política actual y no usa el local cuando basta.
  - **Bloquear por PII:** pierde utilidad. Fue rechazado por el usuario.
- **Consecuencias:**
  - más lógica propia y más tests con servidor y local simulados;
  - el presupuesto y los umbrales de las señales deben medirse (tareas 6.2 y 7.1);
  - añadir un tercer proveedor exigirá la interfaz común prevista en ADR-10.

### D11. ADR-16 · Remoto en modo abierto (amplía ADR-09)

- **Contexto:** ADR-09 limita el remoto a `reparar_json`, `resumen_largo` y `seleccion_herramienta`. El código ya lo usa en modo abierto sin cobertura de ningún ADR, y el usuario decidió permitirlo.
- **Decisión:** el remoto puede producir la respuesta general del modo abierto si se cumplen todas estas condiciones:
  - la consulta está en modo abierto y llegó a generación sin evidencia (capa a, cobertura 0);
  - solo se envían el prompt de sistema general y la pregunta enmascarada;
  - nunca documentos, fragmentos, citas, trazas, correos ni borradores;
  - nunca en modo evidencia;
  - `ATENEA_REMOTE_ENABLED=true` y router distinto de `local_only`;
  - la clave no aparece en logs, SQLite, `/health`, `/trace`, errores ni frontend;
  - el remoto figura como «no verificado» hasta la prueba real registrada (tarea 7.2).
- **Alternativas:**
  - **Mantener ADR-09 tal cual:** el modo abierto queda solo local.
  - **Remoto también en modo evidencia:** expone fragmentos y rompe el perfil offline.
- **Consecuencias:**
  - ADR-12 no cambia: el perfil Demo Day sigue en `local_only`;
  - en desarrollo, el modo abierto puede ser mejor, a costa de allowance y red.

### D12. ADR-13 · Recuperación: BM25 frente a embeddings

- **Contexto:**
  - La recuperación es solo BM25 (`rag.py`); AGENTS.md y ARQUITECTURA.md describen BM25 + MiniLM.
  - El umbral 0,30 de M03 era coseno de MiniLM (`config.py`, comentario del gate).
  - El gate deja sin contestar 5/9 respondibles en calibración (`casos_pruebas.py --calibrar`, 2026-12-03).
- **Decisión:** mantener BM25 y medir primero en el `nucleo_fijo`. Si Recall@4 muestra que la pérdida viene de la recuperación y no del gate, se compara BM25 con BM25 + MiniLM sobre la misma versión del núcleo antes de cambiar nada.
- **Alternativas:**
  - **Embeddings ya:** otra dependencia y otro modelo en memoria, de tamaño y latencia no verificados en este equipo.
  - **Bajar umbrales:** sin un núcleo separado de la calibración, sería sobreajuste.
- **Consecuencias:** las cifras de calidad siguen «no verificadas» hasta las tareas 2 y 3.

### D13. ADR-15 · Interfaz: chat con fuentes locales frente a estética de buscador web

- **Contexto:** la estética de buscador con fuentes ayuda a leer la evidencia, pero imitar un buscador web sugeriría que ATENEA consulta internet.
- **Decisión:**
  - Chat con mensajes, tarjeta de cita desde `citas[]` y panel «Fuentes del Instituto» desde `fuentes[]` (citada frente a consultadas).
  - Rótulo «12 documentos locales» leído de `/health`.
  - Estado del modo siempre visible y traza por mensaje.
  - Componentes: los siete actuales, más `Fuentes.astro` y `Conversacion.astro`; `Escenarios` pasa a ser el estado vacío con sugerencias.
  - Sin dependencias nuevas.
- **Alternativas:**
  - **Clon de buscador web:** engaña sobre la fuente.
  - **Interfaz actual de una sola respuesta:** no muestra la conversación ni las fuentes.
  - **Biblioteca de componentes de chat:** dependencia y riesgo con la CSP.
- **Consecuencias:** la conversación vive en la memoria de la página, no se reenvía al modelo y se pierde al recargar.

### D14. Contratos

Los cambios marcados son la propuesta; el resto es el contrato actual de `backend\app\schemas.py` y `backend\app\main.py`.

**`schemas.py` previsto:**
- Nuevo modelo `Fuente` con `doc_id: str`, `titulo: str`, `fragmento_id: str` y `citada: bool`.
- `ChatSalida` gana `fuentes: list[Fuente]`, **obligatorio**. Siempre presente; `[]` si no hay evidencia.

**`POST /chat`**
- **Entrada:** `mensaje` (1-500) y `modo` (`evidencia` por defecto, o `abierto`).
- **Salida 200:**
  - `consulta_id`, `traza_id`, `respuesta`, `abstenida`;
  - `motivo_abstencion`: `sin_evidencia`, `dato_no_soportado` o **nuevo** `cita_no_verificada`;
  - `citas[]` con `doc_id`, `titulo`, `fragmento_id` y `texto`: la evidencia citada;
  - **nuevo** `fuentes[]` con `doc_id`, `titulo`, `fragmento_id` y `citada`: alimenta el panel; no es una cita;
  - `proveedor` (`local`, `remoto` o `reglas`) y `modelo`;
  - `requiere_aprobacion`, `aprobacion_id`, `accion_propuesta` y `latencia_ms`;
  - `intencion`: los valores actuales más el **nuevo** `sugerencias`;
  - `sin_evidencia`.
- **Invariantes:**
  - toda cita está en `fuentes` con `citada=true`;
  - con `sin_evidencia=true`, `citas=[]` y `fuentes=[]`;
  - si `abstenida=true`, `fuentes=[]`.
- **Cambia el texto del mensaje controlado del modo abierto** (spec `modo-abierto`).
- **Errores:** 400 `mensaje_vacio` o `mensaje_largo`; 422 `modo_invalido` o `validacion`; 500 `error_interno`. El cuerpo lleva `codigo`, `mensaje` y `traza_id`.

**`POST /aprobar`** (sin cambios)
- **Entrada:** `consulta_id`, `aprobacion_id`, `decision` (`aprobar` o `denegar`) y `motivo` opcional.
- **Salida:** `consulta_id`, `aprobacion_id`, `estado`, `resultado` y `traza_id`.
- **Errores:** 404 `solicitud_no_encontrada`; 409 `solicitud_no_pendiente`; 422 `decision_invalida`.

**`GET /trace/{consulta_id}`**
- **Forma:** la misma (`pasos`, `recuperaciones`, `citas`, `aprobaciones`, `inferencias`).
- **Pasos nuevos:** `router` y `verificar_cita`.
- **Motivos nuevos** de `inferencias`: los de D6.
- **Errores:** 404 `traza_no_encontrada`.

**`GET /health`**
- **Forma:** sin cambios.
- **`proveedores.remoto`:** exactamente `estado`, `configurado`, `habilitado`, `modelo` y `ultimo_error`. Nunca la clave, la URL ni la sesión.
- **Presupuesto de tokens:** no se expone; se ve en la traza.

### D15. Modelo de datos de trazas

**Tablas actuales** (`backend\app\db.py`, `ESQUEMA`): `consultas`, `recuperaciones`, `citas`, `pasos`, `aprobaciones` e `inferencias`.

| Qué | Hoy | Cambio |
|---|---|---|
| Texto de la consulta | `consultas.texto_hash` (SHA-256); nunca el texto | ninguno |
| Respuesta | `consultas.respuesta_redactada` (correo y teléfono ocultos) | enmascaramiento ampliado de D9 |
| Modo | Solo dentro del texto del paso `enrutar` | nueva columna `consultas.modo` |
| Decisión del router | No existe | paso `router` con estimación, presupuesto, método y orden; sin texto de la pregunta |
| Argumentos y resultados | `pasos.argumentos_json` y `resultado`, redactados | enmascaramiento ampliado |
| Proveedor y errores | `inferencias` con códigos | motivos nuevos de D6 |
| Clave, URL del remoto y sesión | nunca | ninguno; un test lo comprueba |

La migración es aditiva: `ALTER TABLE consultas ADD COLUMN modo TEXT` si falta, y las filas antiguas quedan con `modo=NULL`.

### D16. Riesgos de alucinación y cómo se miden

| Riesgo | Dónde | Medida | Mitigación |
|---|---|---|---|
| Cita hacia un fragmento inexistente o excluido | Regresión del índice o del corpus | Citas inválidas = 0 (núcleo) | Verificador D4 |
| Cifra o fecha inventada al reescribir | Local en modo evidencia | Afirmaciones no soportadas = 0 (núcleo, modo con modelo) | Filtro D4; el extractivo pasa siempre |
| Respuesta con cita correcta que no contesta | Frase extractiva mal elegida | Precisión de cita y revisión de una muestra | Se reporta |
| Dato del Instituto inventado en modo abierto | Local o remoto | Métrica general de bloqueo y señal `dato_institucional` | Bloqueo por cobertura > 0 y capas b y c; validación de la salida |
| Salida degenerada del local | `auto` | Distribución de motivos `local_rechazado:<señal>` | Paso al remoto |
| El remoto inventa sin que lo detecten las señales | `auto` y `remote_only` | Muestra de la prueba real; no medible en general | Prompt prudente y solo preguntas con cobertura 0; no se promete exactitud |
| Datos personales no detectados enviados al remoto | Nombres y direcciones atípicas | Tests con casos ficticios; no medible en general | Enmascaramiento de mejor esfuerzo, declarado |
| Abstención excesiva | Gate | Cobertura de respondibles en el núcleo | Recalibrar solo con `calibracion` (ADR-13) |

### D17. Entrada universal y modo auto (2026-12-03)

**Origen.** La traza `2853cd293b1246ccb645e38039770e03`, observada por el usuario, mostró tres fallos:
- «Holaaa» no se reconoció y fue al RAG;
- el local respondió, pero se rechazó con `local_rechazado:no_responde`;
- la interfaz mostró `modelo=no_disponible`.

**Decisiones.**
- **Clasificación antes del RAG, por reglas.** Orden: sugerencias, correo, cálculo, cortesía, internet, aclaración y consulta. Las letras repetidas se colapsan («Holaaa» → «hola»). El tecleo al azar va a aclaración, nunca a la abstención documental (spec `entrada-universal`).
- **Institucional frente a general.** Una consulta es institucional si comparte algún término con el fragmento mejor recuperado, medido sin datos personales (D9). Es la misma medida que ya usaba el bloqueo del modo abierto.
- **Tres modos de consulta:**
  - `evidencia`: siempre RAG; es el valor por defecto de la API, para los 9 casos;
  - `auto`: institucional → RAG solo con el local; general → router; es el valor por defecto de la interfaz;
  - `abierto`: general → router; institucional → límite `tema_institucional` por reglas.
- **Resultado del router.** `Router.responder` devuelve la salida aceptada y la lista de intentos. Sin salida válida, la respuesta informa el último intento tal como fue: proveedor, modelo y motivo. `modelo="no_disponible"` queda solo para un proveedor no disponible o no configurado. Un remoto que falla conserva su modelo y su código de error.
- **Campos nuevos de `ChatSalida`:** `modo`, `desenlace`, `motivo_proveedor` y `fallback`. La traza registra el paso `desenlace`.
- **Mensaje controlado:** «No pude generar una respuesta válida ahora.» Sustituye al anterior, que nombraba el modo abierto aunque la consulta llegara por `auto`.
- **Internet:** límite declarado `sin_busqueda_web`. No hay búsqueda web ni se simula.

**Alternativas descartadas.**
- Que el modelo clasifique la intención: añade latencia y no es determinista. Las reglas se prueban con tests.
- Mandar «Holaaa» al modo abierto: un saludo no necesita un modelo, y el local de 0,5B lo rechazaba por `no_responde`.

**Límites.**
- La clasificación institucional es léxica. Una pregunta general que comparte una palabra con el corpus («¿Qué horario tiene el Louvre?») va al RAG y se abstiene.
- Las reglas de aclaración no reconocen todo el tecleo al azar. Un texto con vocales que no forma palabras («blabla») va a consulta.

## Risks / Trade-offs

- **[Riesgo] El núcleo lo etiqueta el mismo equipo.** → Etiquetar leyendo el fragmento, congelarlo antes de ver resultados y anotar la justificación en `nota`.
- **[Riesgo] El presupuesto mal fijado** manda demasiado al remoto (allowance) o al local (calidad). → Medirlo en la tarea 7.1 y revisar la distribución de motivos.
- **[Riesgo] Las señales heurísticas tienen falsos positivos** (rechazan una salida buena) y falsos negativos. → Registrar las señales en la traza y revisar una muestra antes de fijar umbrales.
- **[Riesgo] La prueba real consume allowance** de OpenCode Go y depende de la región «Global» (ARQUITECTURA §8.4). → Una sola pregunta corta; si falla, se registra el código y el remoto sigue «no verificado».
- **[Riesgo] El nuevo texto del mensaje controlado** rompe tests y la expectativa de quien grabó la demo. → Tests actualizados en la misma tarea; el perfil Demo Day ya grabado no cambia.
- **[Riesgo] El rediseño de la interfaz rompe la grabación o la accesibilidad.** → Conservar los ids que usa `casos_pruebas.py` y repetir 420 px y teclado.
- **[Compromiso] Sin multi-turno:** más simple y no filtra contexto al remoto, pero no entiende continuaciones.
- **[Compromiso] Enmascarar en vez de bloquear:** más útil, menos privado; declarado en ADR-14.

## Migration Plan

1. Todo se hace después del Demo Day (3 de diciembre de 2026, 09:00). El perfil `arrancar_demo.ps1 -SoloLocal` no cambia.
2. Antes de implementar, se toma un respaldo comprimido (tarea 0.1); no hay Git.
3. **Backend:**
   - cambios aditivos: `fuentes`, el motivo `cita_no_verificada`, la intención `sugerencias`, la columna `modo` y los pasos de traza;
   - cambios de comportamiento: el orden de `auto` y el texto del mensaje controlado, con sus tests en la misma tarea.
4. **Interfaz:** se construye en `frontend\src` y se publica en `frontend\dist`. `frontend\legacy` sigue como respaldo con `ATENEA_FRONTEND=legacy`; no lee `fuentes` y lo ignora.
5. **Reversión:** restaurar el respaldo. La columna `consultas.modo` puede quedarse, porque es opcional.

## Open Questions

Ninguna que cambie los specs o las tareas. Las decisiones del usuario del 2026-12-03 cerraron:
- ADR-09;
- `remote_only`;
- `auto` con dos modelos;
- datos personales;
- `fuentes[]`;
- el tamaño del conjunto.

Quedan valores por **medir**, no por decidir; cada uno tiene su tarea:
- `ATENEA_LOCAL_PRESUPUESTO_TOKENS` (tarea 7.1);
- `ATENEA_SENAL_REPETICION_MIN` (tarea 6.2);
- si llama-server y Go envían `finish_reason` (tarea 6.2);
- si existe `POST /tokenize` (tarea 7.1).
