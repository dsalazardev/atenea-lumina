# UML · ATENEA Lumina

**Versión:** 1.2 · 2 de diciembre de 2026.
**Qué cambió:** la v1.2 corrige tres puntos y coma en secuencias (dos notas y un mensaje) que rompían el render y valida los 13 diagramas con mmdc 12.2.0; actualiza la contradicción de velocidad a la medición real de llama.cpp.
**Alcance:** diagramas Mermaid del sistema descrito en `B\docs\ARQUITECTURA.md`, con la capa de inferencia híbrida.
**Regla:** cada diagrama explica qué decide y qué no. Los nombres van en español; las etiquetas con acentos o dos puntos van entre comillas. No se incrustaron imágenes ni PlantUML; los SVG de validación son temporales. Las fuentes web se citan como `[S1]` a `[S16]` y se detallan al final; la arquitectura las reproduce en su sección 13.

**Perfil del Demo Day:** los diagramas describen el sistema completo, pero la demostración usa `ATENEA_ROUTER_MODE=local_only` y `ATENEA_REMOTE_ENABLED=false`. El proveedor remoto es OpenCode Go con DeepSeek V4.1 Flash 1017 (ID `deepseek-v4.1-flash`, incluido en la suscripción Go); es una opción de desarrollo y evaluación, no una dependencia del video.
**Validación de render:** 13/13 diagramas con mmdc 12.2.0 el 2 de diciembre de 2026; se corrigieron tres puntos y coma en secuencias que rompían el parser.
**Convención de rutas:** las rutas `A\Módulo 08...` usan la misma abreviatura que `ARQUITECTURA.md`; la carpeta completa es `A\Módulo 08 - Demo Day IA hecha en Caldas\01 - Contenido académico\Texto (Markdown)`.

---

## 1. Clases del dominio

**Qué decide:** las entidades que el sistema necesita para responder, citar, ejecutar herramientas, elegir proveedor y auditar. **Qué no decide:** la forma de persistirlas ni el orden de las llamadas; la persistencia está en la sección 6 de `ARQUITECTURA.md` y el orden en los diagramas de secuencia.

```mermaid
classDiagram
  class Documento {
    +String id
    +String titulo
    +String estado
    +String vigencia
    +String tema
    +String texto
  }
  class Fragmento {
    +String id
    +String docId
    +String seccion
    +String texto
    +Float score
  }
  class Recuperacion {
    +String id
    +String consultaId
    +String docId
    +String fragmentoId
    +Float score
    +String estadoDoc
    +Int posicion
  }
  class Consulta {
    +String id
    +String textoHash
    +String modo
    +DateTime creadaEn
    +String proveedorSolicitado
  }
  class Respuesta {
    +String id
    +String consultaId
    +String texto
    +Boolean abstenida
    +String motivo
    +String proveedor
    +String modelo
    +Boolean fallback
    +Float costoUsd
    +Int latenciaMs
  }
  class Cita {
    +String id
    +String respuestaId
    +String docId
    +String fragmentoId
    +String titulo
  }
  class Herramienta {
    +String nombre
    +Boolean sensible
    +String esquema
  }
  class Paso {
    +String id
    +String consultaId
    +Int numero
    +String nodo
    +String proveedor
    +String modelo
    +String herramienta
    +String argumentosJson
    +String resultado
    +Float allowance
    +Int ms
  }
  class Traza {
    +String id
    +String consultaId
    +DateTime iniciadaEn
    +String estado
    +String versionModelo
    +String proveedorFinal
  }
  class Aprobacion {
    +String id
    +String pasoId
    +String decision
    +String decididoPor
    +DateTime decididoEn
    +String motivo
  }
  class Proveedor {
    +String nombre
    +String tipo
    +String baseUrl
    +String modelo
    +Boolean disponible
  }
  class Enrutador {
    +String modo
    +String ultimoMotivo
    +elegir(tarea, sensible)
  }
  Documento "1" --> "*" Fragmento : contiene
  Consulta "1" --> "*" Recuperacion : usa
  Recuperacion "*" --> "1" Fragmento : recupera
  Consulta "1" --> "1" Respuesta : produce
  Respuesta "1" --> "*" Cita : incluye
  Cita "*" --> "1" Fragmento : apunta
  Consulta "1" --> "*" Paso : registra
  Consulta "1" --> "1" Traza : genera
  Paso "*" --> "0..1" Herramienta : usa
  Traza "1" --> "*" Paso : ordena
  Paso "1" --> "0..1" Aprobacion : requiere
  Respuesta "*" --> "0..1" Proveedor : responde
  Traza "*" --> "0..1" Proveedor : termina en
  Enrutador "1" --> "*" Proveedor : elige
```

**Lectura del cambio:** `Proveedor` y `Enrutador` son clases de diseño, no tablas nuevas; `local` y `remoto` son instancias de `Proveedor`. `Respuesta` incorpora `proveedor`, `modelo`, `fallback` y `costoUsd`; `Traza` guarda el proveedor final. El detalle de persistencia está en `ARQUITECTURA.md` §6.

---

## 2. Secuencia · consulta resuelta

**Qué decide:** el orden de una consulta que sí tiene evidencia: recuperar, generar, verificar y citar. **Qué no decide:** el contenido del prompt ni la calidad del modelo; eso depende del motor y se mide en M03. En el Demo Day el modelo es el proveedor local; el remoto está apagado.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant R as Recuperacion
  participant M as Modelo local
  participant F as Filtro
  participant T as Traza
  U->>I: Escribe la consulta
  I->>A: POST /chat
  A->>T: crea consulta_id y traza_id
  T-->>A: identificadores
  A->>R: buscar(consulta, k=4)
  R-->>A: fragmentos con doc_id, score y estado
  A->>A: filtrar estados y umbral 0.30
  A->>M: prompt V3 + fragmentos delimitados
  M-->>A: respuesta corta
  A->>F: verificar cifras, datos personales y cita
  F-->>A: respuesta válida + cita del programa
  A->>T: guarda recuperación, respuesta y cita
  A-->>I: respuesta + citas + traza_id
  I-->>U: muestra respuesta, documento y fuente
```

---

## 3. Secuencia · consulta sin evidencia

**Qué decide:** que la abstención ocurre antes de llamar al modelo y que no se inventa una cita. **Qué no decide:** si la abstención es semánticamente correcta en todos los casos; eso se mide con la batería de M05, donde hoy falla 4/4.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant R as Recuperacion
  participant F as Filtro
  participant T as Traza
  U->>I: Pregunta sin respaldo documental
  I->>A: POST /chat
  A->>R: buscar(consulta, k=4)
  R-->>A: fragmentos por debajo del umbral
  A->>A: gate de evidencia sin fragmento válido
  A->>F: construir abstención con motivo
  F-->>A: respuesta abstenida, citas vacías
  A->>T: guarda abstención y motivo
  A-->>I: abstenida=true, citas=[]
  I-->>U: "No puedo confirmarlo con los documentos disponibles."
  Note over A,T: No se llama al modelo y no se inventa una cita.
```

---

## 4. Secuencia · herramienta sensible

**Qué decide:** que la aprobación humana es un estado del programa, no una instrucción del prompt, y que la denegación impide la ejecución. **Qué no decide:** quién aprueba en producción ni cómo se autentica; en la demo es una persona frente al navegador. La acción sensible nunca se enruta al proveedor remoto.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant G as Agente / workflow
  participant H as Herramienta
  participant P as Aprobacion
  participant T as Traza
  U->>I: "Envía un correo a secretaría"
  I->>A: POST /chat
  A->>G: decidir acción
  G-->>A: propone redactar_correo
  A->>P: crea solicitud pendiente
  P-->>I: muestra propuesta y argumentos
  I-->>U: pide aprobación
  alt La persona aprueba
    U->>I: aprobar
    I->>A: POST /aprobar (aprobar)
    A->>H: ejecutar redactar_correo
    H-->>A: borrador
    A->>T: registra aprobación y ejecución
    A-->>I: acción ejecutada
  else La persona deniega
    U->>I: denegar
    I->>A: POST /aprobar (denegar)
    A->>H: no ejecutar
    H-->>A: sin efecto
    A->>T: registra denegación
    A-->>I: acción denegada
  end
```

---

## 4.1 Secuencia · consulta con enrutamiento al proveedor local y respuesta con cita

**Qué decide:** que la elección de proveedor ocurre antes de generar, que la regla por defecto es local y que la respuesta informa proveedor, modelo y ausencia de respaldo. **Qué no decide:** la calidad del texto ni la corrección de la cita; eso lo comprueban el filtro y la batería de M03.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant E as Enrutador
  participant L as Proveedor local
  participant R as Recuperacion
  participant F as Filtro
  participant T as Traza
  U->>I: consulta
  I->>A: POST /chat
  A->>E: elegir(tarea=consulta_corta, sensible=false)
  E->>E: aplicar regla local por defecto
  E->>L: health()
  L-->>E: disponible
  E-->>A: proveedor=local, motivo=regla_local
  A->>R: buscar(k=4)
  R-->>A: fragmentos con doc_id y score
  A->>L: POST /v1/chat/completions
  L-->>A: respuesta corta
  A->>F: verificar cita y datos
  F-->>A: respuesta válida
  A->>T: proveedor=local, modelo, tokens, latencia
  A-->>I: respuesta + cita + proveedor/modelo
  I-->>U: respuesta con cita
  Note over A,T: fallback=false, no se consulta el remoto.
```

---

## 4.2 Secuencia · el local falla y el sistema responde por el remoto, con traza

**Qué decide:** que el respaldo remoto es una sola tentativa, que exige red, clave, permiso de privacidad y consumo dentro del allowance de Go, y que la traza registra el cambio de proveedor. **Qué no decide:** que el remoto sea mejor en todos los casos; solo cubre las tareas no sensibles donde el local falla, y en el Demo Day está apagado. El remoto es OpenCode Go: base `https://opencode.ai/inference/go/openai/v1` y cabecera `x-opencode-session` `[S15][S16]`.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant E as Enrutador
  participant L as Proveedor local
  participant P as Privacidad
  participant X as Proveedor remoto
  participant T as Traza
  U->>I: consulta
  I->>A: POST /chat
  A->>E: elegir(tarea, sensible)
  E->>L: intento local
  L-->>E: timeout o error
  E->>P: verificar texto y permiso
  P-->>E: permitido, texto ficticio
  E->>T: fallback=true, motivo=timeout_local
  E->>X: POST /go/openai/v1/chat/completions + x-opencode-session
  X-->>E: respuesta + usage.cost + opencode.allowance
  E->>T: proveedor=remoto, modelo, tokens, costo, latencia
  E-->>A: respuesta
  A-->>I: respuesta + proveedor=remoto + fallback=true
  I-->>U: respuesta con aviso de respaldo
  Note over E,X: Solo tareas no sensibles, un solo respaldo y, si el remoto falla, 503.
```

---

## 4.3 Secuencia · sin red, el sistema se degrada y responde solo con lo que el local permite

**Qué decide:** que la falta de red no bloquea el arranque ni la consulta; el remoto se deshabilita y el sistema sigue en local. **Qué no decide:** la latencia de la comprobación de red ni el comportamiento del sistema operativo; el diseño usa un health local y no espera al remoto.

```mermaid
sequenceDiagram
  autonumber
  participant U as Usuario
  participant I as Interfaz
  participant A as API
  participant E as Enrutador
  participant H as Health remoto
  participant L as Proveedor local
  participant T as Traza
  U->>I: consulta
  I->>A: POST /chat
  A->>E: elegir(tarea, sensible)
  E->>H: comprobar red
  H-->>E: sin_red
  E->>E: modo local_only, remoto deshabilitado
  E->>L: generar respuesta
  L-->>E: respuesta
  E->>T: proveedor=local, motivo=sin_red
  E-->>A: respuesta
  A-->>I: respuesta + aviso modo local sin red
  I-->>U: respuesta local
  Note over E,L: La demo funciona sin internet.
```

---

## 5. Máquina de estados del ciclo del agente

**Qué decide:** los estados y las salidas de seguridad del ciclo: responder, abstenerse o detenerse por pasos, repetición o salida inválida. **Qué no decide:** el contenido de la decisión del modelo ni la calidad de la herramienta; eso se valida antes de ejecutar. La decisión de proveedor ocurre antes de `Responder` y se detalla en 5.1.

```mermaid
stateDiagram-v2
  [*] --> Inicio
  state "Detener por pasos" as DetenerPasos
  state "Detener por repetición" as DetenerRepeticion
  state "Detener por salida inválida" as DetenerSalidaInvalida
  Inicio --> Recuperar: consulta válida
  Recuperar --> Abstenerse: sin evidencia
  Recuperar --> Decidir: evidencia suficiente
  Decidir --> Validar: propone herramienta
  Decidir --> Responder: respuesta directa
  Validar --> DetenerSalidaInvalida: JSON inválido (dos intentos)
  Validar --> DetenerRepeticion: llamada repetida
  Validar --> Decidir: argumento inválido (reintento)
  Validar --> Aprobar: herramienta sensible
  Validar --> Ejecutar: herramienta no sensible
  Aprobar --> Ejecutar: aprobada
  Aprobar --> Responder: denegada
  Ejecutar --> Decidir: observación
  Decidir --> DetenerPasos: máximo de pasos
  Responder --> [*]
  Abstenerse --> [*]
  DetenerPasos --> [*]
  DetenerRepeticion --> [*]
  DetenerSalidaInvalida --> [*]
```

---

## 5.1 Máquina de estados del proveedor

**Qué decide:** los cuatro estados del enrutador y las transiciones que permiten saber si el sistema está local-only, degradado, sin red o en respaldo. **Qué no decide:** la causa de la caída ni el detalle del error; eso queda en la traza (`error_codigo`) y en `/health`.

```mermaid
stateDiagram-v2
  state "Disponible" as DIS
  state "Degradado" as DEG
  state "Sin red" as SIN
  state "En respaldo" as RES
  [*] --> DIS
  DIS --> RES: timeout local con remoto
  DIS --> DEG: timeout local sin remoto
  RES --> DIS: local recuperado
  DIS --> DEG: remoto 401/429/5xx
  RES --> DEG: remoto falla
  DEG --> SIN: sin conectividad
  SIN --> DEG: red restaurada
  DEG --> DIS: remoto recuperado
  RES --> SIN: sin red
  SIN --> RES: local falla y remoto vuelve
```

**Lectura:** `Disponible` es el estado normal con local sano y remoto configurado; `Degradado` es local-only porque el remoto falló; `Sin red` es local-only porque no hay conectividad; `En respaldo` es el estado en el que el remoto sustituye al local porque el local falló. En `Disponible`, el remoto solo se usa para las tareas que la regla 8.2 le asigna (reparar JSON, resumen largo o selección en modo agente); no sustituye al local para una consulta normal. En el Demo Day solo se usan `Disponible` y, si algo falla, `Degradado` o `Sin red`; `En respaldo` está deshabilitado.

---

## 6. Actividad de la petición

**Qué decide:** el recorrido completo del texto del usuario a la respuesta con cita, incluyendo las decisiones de evidencia, herramienta y aprobación. **Qué no decide:** los tiempos de cada paso ni el formato de la traza; eso está en el presupuesto de `ARQUITECTURA.md` y en el modelo de datos. La elección de proveedor se detalla en 6.1.

```mermaid
flowchart TD
  A["Texto del usuario"] --> B["Validar y normalizar"]
  B --> C["Recuperar fragmentos<br/>BM25 + denso + filtro"]
  C --> D{"¿Hay evidencia<br/>con score ≥ 0.30?"}
  D -- "No" --> E["Abstención con motivo"]
  D -- "Sí" --> F["Construir prompt V3"]
  F --> G["Generar respuesta corta"]
  G --> H{"¿Propone herramienta?"}
  H -- "No" --> I["Verificar cifras y adjuntar cita"]
  H -- "Sí" --> J{"¿Es sensible?"}
  J -- "No" --> K["Ejecutar herramienta"]
  J -- "Sí" --> L["Solicitar aprobación"]
  L --> M{"¿Aprobada?"}
  M -- "Sí" --> K
  M -- "No" --> N["Acción denegada"]
  K --> O{"¿Quedan pasos?"}
  O -- "Sí" --> G
  O -- "No" --> P["Detener por pasos"]
  I --> Q["Filtrar salida"]
  N --> Q
  P --> Q
  Q --> R["Guardar traza"]
  R --> S["Respuesta al usuario"]
  E --> R
```

---

## 6.1 Actividad del enrutador

**Qué decide:** el orden de las comprobaciones del enrutador: sensibilidad, disponibilidad local y condiciones del remoto. **Qué no decide:** el contenido del prompt ni la calidad de la respuesta; eso ocurre después, en el proveedor elegido.

```mermaid
flowchart TD
  A["Consulta validada"] --> B{"¿Tarea sensible?"}
  B -- "Sí" --> C["Local, nunca remoto"]
  B -- "No" --> D{"¿Local disponible?"}
  D -- "Sí" --> E["Generar con local"]
  D -- "No" --> F{"¿Remoto habilitado, red, privacidad y costo?"}
  F -- "Sí" --> G["Generar con remoto<br/>un solo intento"]
  F -- "No" --> H["503 o abstención"]
  E --> I["Filtro y traza"]
  G --> I
  C --> I
  H --> I
```

---

## 7. Despliegue

**Qué decide:** qué procesos corren en el portátil, en qué puerto, qué queda en CPU y cuál es el destino remoto opcional. **Qué no decide:** la configuración de red del evento ni el proyector; el sistema solo escucha en `127.0.0.1:8000` y el remoto se usa solo si se enciende explícitamente.

```mermaid
flowchart LR
  subgraph L["Portátil del Demo Day · Windows 11"]
    B["Navegador<br/>localhost:8000"]
    subgraph P["Proceso Python"]
      A["FastAPI :8000"]
      E["Enrutador de inferencia"]
      M["llama.cpp :9931<br/>Qwen2.5-0.5B-Instruct Q8_0<br/>CPU"]
      I["Índice BM25 + MiniLM<br/>12 documentos"]
      S["SQLite<br/>trazas"]
    end
    G["iGPU AMD 2 GB<br/>no usada"]
  end
  subgraph R["Remoto opcional"]
    O["OpenCode Go<br/>DeepSeek V4.1 Flash 1017<br/>/go/openai/v1/chat/completions"]
  end
  B --> A
  A --> B
  A --> E
  E --> M
  E -. "HTTPS + clave + x-opencode-session,<br/>solo si ATENEA_REMOTE_ENABLED=true" .-> O
  A --> I
  A --> S
  G -. "sin ROCm; no se usa" .-> M
```

**Lectura:** el portátil contiene todo lo necesario para la demo. La arista punteada hacia `OpenCode Go` está inactiva en el Demo Day; si se activa, el tráfico sale por HTTPS a `https://opencode.ai/inference/go/openai/v1`, lleva la clave del entorno y la cabecera `x-opencode-session`, y consume el allowance de la suscripción Go. La clave nunca se escribe en el diagrama ni en la base de datos.

---

## 8. Componentes

**Qué decide:** la relación entre recuperación, enrutador, proveedores, agente, herramientas, frenos y filtro de salida. **Qué no decide:** el orden temporal de una consulta; eso está en los diagramas de secuencia y de actividad.

```mermaid
flowchart LR
  UI["Interfaz"] --> API["API FastAPI"]
  API --> ORQ["Orquestador"]
  ORQ --> REC["Recuperación"]
  ORQ --> PRO["Prompt"]
  ORQ --> AG["Agente / workflow"]
  AG --> TOOLS["Herramientas"]
  AG --> BRAKE["Frenos"]
  BRAKE --> APR["Aprobación"]
  PRO --> E["Enrutador de inferencia"]
  AG --> E
  E --> MOT["Proveedor local<br/>llama.cpp"]
  E -. "opcional" .-> REM["Proveedor remoto<br/>OpenCode"]
  MOT --> OUT["Filtro de salida"]
  REM --> OUT
  REC --> OUT
  OUT --> TR["Trazas"]
  TR --> EVAL["Evaluación offline"]
```

**Lectura:** el enrutador es el único punto que decide proveedor; ni el prompt ni el agente lo eligen por su cuenta. La aprobación (`APR`) está separada de los frenos y nunca se delega al remoto.

---

## 9. Coherencia entre diagramas y arquitectura

| Diagrama | Sección de `ARQUITECTURA.md` | Escenario del Demo Day |
|---|---|---|
| Clases del dominio | 6 · Modelo de datos; 8.5 · Observabilidad | Los tres: vocabulario común |
| Secuencia · consulta resuelta | 7 · Flujo; ADR-05 | Escenario 1 |
| Secuencia · consulta sin evidencia | 7 · Flujo; ADR-05 | Escenario 3 |
| Secuencia · herramienta sensible | 7 · Flujo; ADR-06 | Escenario 2 |
| Secuencia · enrutamiento local | 7 · Flujo; 8.2 · Reglas; ADR-09 | Escenario 1 |
| Secuencia · respaldo remoto | 8.3 · Política de respaldo; ADR-09 y ADR-11 | Desarrollo; no en la demo |
| Secuencia · sin red | 8.3 · Política de respaldo; ADR-12 | Los tres, si falla la red |
| Máquina de estados del agente | 4 · Componentes; ADR-06 y ADR-07 | Escenarios 2 y 3 |
| Máquina de estados del proveedor | 8.2 · Reglas; 8.3 · Respaldo | Los tres, estado del sistema |
| Actividad de la petición | 7 · Flujo de una consulta | Los tres |
| Actividad del enrutador | 8.2 · Reglas del enrutador | Los tres |
| Despliegue | 3 · Contenedores; 10 · Memoria y rendimiento | Los tres |
| Componentes | 4 · Componentes internos | Escenario 2 |

**Cobertura de los tres escenarios:** el escenario 1 tiene su secuencia propia y la secuencia de enrutamiento local; el 2 tiene la secuencia de herramienta sensible, la máquina de estados y la actividad; el 3 tiene la secuencia sin evidencia y la rama de abstención de la actividad. Los tres aparecen también en la actividad y en el despliegue.

### 9.1 Requisitos del Demo Day, sección y diagrama

| Requisito del M08 | Sección de `ARQUITECTURA.md` | Diagrama que lo cubre |
|---|---|---|
| Capacidad 1 · Modelo de lenguaje: identificación y justificación del modelo seleccionado | ADR-02 · Modelo y cuantización; §10 · Memoria y rendimiento | 1 · Clases (`Proveedor`); 7 · Despliegue |
| Capacidad 2 · Ingeniería de prompts: instrucciones que orienten el comportamiento | §4 · Componentes (Prompt); §7 · Flujo | 2 · Consulta resuelta; 4.1 · Enrutamiento local |
| Capacidad 3 · Gestión del conocimiento: información contextual o mecanismos de recuperación | §3 · Contenedores (índice); §7 · Flujo | 2 · Consulta resuelta; 4.1 |
| Capacidad 4 · Herramientas: integración de funciones que amplíen las capacidades | §4 · Componentes; §7 · Flujo | 4 · Herramienta sensible; 5 · Estados del agente; 8 · Componentes |
| Capacidad 5 · Sistemas agénticos: selección y ejecución de acciones según la solicitud | ADR-07 · Agente o workflow; §7 · Flujo | 5 · Estados del agente; 6 · Actividad |
| Capacidad 6 · Evaluación: pruebas de funcionamiento y análisis de resultados | §4 · Componentes (evaluación); §10; §11 | No hay diagrama de batería; se cubre con los CSV de M03-M06 y las tablas de §10-§11 |
| Capacidad 7 · Seguridad y responsabilidad: riesgos, limitaciones y controles básicos | ADR-05, ADR-06, ADR-11; §11 | 3 · Consulta sin evidencia; 4 · Herramienta sensible; 5.1 · Estados del proveedor |
| Escenario 1 · Comprender y responder | §7 · Flujo; tabla de escenarios | 2 · Consulta resuelta; 4.1 |
| Escenario 2 · Pasar de la respuesta a la acción | §7 · Flujo; §5.2 | 4 · Herramienta sensible; 6 · Actividad |
| Escenario 3 · Reconocer los límites | §7 · Flujo; ADR-05 | 3 · Consulta sin evidencia; 6 · Actividad |
| Video individual de máximo 2:30, con 6 segmentos (10/20/25/65/20/10 s) | §1 · Resumen; §3.1 · Perfil Demo Day | 7 · Despliegue (qué se graba); no hay diagrama de guion |
| Ficha técnica: 10 campos (8 de contenido + 2 enlaces) | §3.1 · Perfil Demo Day | No hay diagrama; es un documento |
| Ocho comprobaciones previas: video individual ≤2:30, problema y decisiones, funcionamiento real, tres pruebas, resultados/límites/controles, sin claves ni datos personales, enlace accesible, ficha y desarrollo adjuntos | §3.1 · Perfil Demo Day; §12 · Fuera de alcance | No hay diagrama; es una lista de verificación |
| No es necesario usar todas las tecnologías; si no hay ajuste fino, explicar por qué | ADR-08; §12 · Fuera de alcance | No hay diagrama; se explica en la ficha y el video |

**Fuente de los requisitos:** `A\Módulo 08...\El desafío final Demo Day.md` (siete capacidades, líneas 20-33; tres escenarios, líneas 43-51); `A\Módulo 08...\Presenta lo que has construido.md` (video individual, 2:30, estructura de 150 s, tres evidencias y rúbrica, líneas 12-104); `A\Módulo 08...\Prepara tu Demo Day.md` (ficha de 10 campos, líneas 58-72; ocho comprobaciones, líneas 73-85). Los requisitos de video, ficha y comprobaciones no se cubren con diagramas: se marcan como «no hay diagrama» y se resuelven en los documentos del M08.

### 9.2 Contradicciones y resoluciones

1. **Frontend.** `B\IDEA.md` dice Angular 21 PWA; la arquitectura usa HTML + JavaScript mínimo. La razón está en el ADR-04 y en `VIABILIDAD.md`: no hay tiempo para el build y el M08 no exige interfaz. **Resuelto:** el HTML es el camino del Demo Day; Angular queda fuera.
2. **LoRA.** `B\IDEA.md` describe el adaptador Lumina como parte del sistema; la arquitectura lo deja fuera del camino crítico (ADR-08) porque es un PEFT de PyTorch, el motor es llama.cpp y la revisión humana de M04 favorece al few-shot. **Resuelto:** se conserva como evidencia, no se ejecuta en la demo.
3. **Abstención.** `B\IDEA.md` dice «abstención real»; la evidencia de M05 dice 4/4 fallos. La arquitectura propone un gate determinista, pero no afirma que el problema esté resuelto (ADR-05 y riesgos). **Abierto:** es la prioridad uno; se mide y se declara.
4. **Modelo.** `M01...\Ficha_Decision_01.pdf` recomienda A (API), no Qwen; la arquitectura v1.0 usaba Qwen local. **Reconciliado en parte por el híbrido:** el camino remoto materializa la opción de API que recomendaba M01, aunque no es el mismo proveedor que evaluó; el camino local sigue siendo Qwen para garantizar el Demo Day sin internet. El ADR-09 documenta la coexistencia y el ADR-12 fija el perfil local-only. No se borra la decisión de M01: se integra como proveedor opcional.
5. **Agente.** `B\IDEA.md` presenta un agente con herramientas; M06 mide 2/14 para el agente y 9/14 para el workflow. La arquitectura usa workflow por defecto (ADR-07). **Resuelto:** el agente queda como modo de comparación, no como camino principal.
6. **Formato.** `B\IDEA.md` dice «en parejas»; el M08 exige presentación y video individuales. La arquitectura es individual y no depende de un segundo integrante. **Abierto:** es una decisión administrativa, no técnica.
7. **Fecha.** El M08 fija el evento el 3 de diciembre a las 09:00; la ruta del curso dice cierre el 4 de diciembre. La arquitectura no depende de la fecha, pero el plan de `VIABILIDAD.md` usa el 3 de diciembre como hito del video. **Resuelto en el plan:** el video se graba antes del 3; la entrega administrativa puede ser el 4.
8. **«Sin API de terceros» frente al híbrido.** La versión 1.0 de `ARQUITECTURA.md` decía que el sistema no llamaba a una API; la versión 1.1 añade un proveedor remoto opcional. **Resuelto:** el valor por defecto es local; el remoto está apagado en el Demo Day (`ATENEA_REMOTE_ENABLED=false`, `ATENEA_ROUTER_MODE=local_only`); el ADR-12 lo fija. La frase «sin API» se corrige a «sin API por defecto».
9. **Capa gratuita de OpenCode.** Un cliente externo con clave no puede usar los modelos free: “Free-tier chat models are only available from within OpenCode; other clients receive HTTP `403`, even with an API key. Use paid models or a Go subscription from other clients.” `[S1]`. **Resuelto:** el diseño usa DeepSeek V4.1 Flash 1017, incluido en OpenCode Go (`deepseek-v4.1-flash`) `[S2][S14][S15]`, o el local; no usa los modelos free desde el cliente externo.
10. **iGPU AMD de 2 GB.** La matriz de compatibilidad de ROCm 10.2 lista APUs Ryzen AI Max/AI 400/300/200/100 y no lista esta iGPU `[S11]`; AMD documenta iGPU con ROCm, DirectML o Lemonade `[S10]`, y DirectML exige ONNX `[S13]`. **Resuelto:** no se usa; la inferencia es en CPU.
11. **Tamaños y RAM del modelo.** La versión 1.0 usaba estimaciones; la 1.2 usa los tamaños de las fichas GGUF `[S6][S7][S8]` y la medición real de Q8_0 en este Ryzen: 670,5 MB de RSS máximo (`docs/evidencias/llamacpp_medicion_2026-12-02.csv`). La RSS de `[S9]` se mantiene solo como referencia para las filas de 1.5B/3B, que no se midieron.
12. **Velocidad de 11,92 tok/s.** Es una medición de PyTorch int8 en CPU (M06), no de llama.cpp. **Resuelto:** se usa como referencia de PyTorch; llama.cpp Q8_0 se midió en este Ryzen a 45,46 tok/s (`docs/evidencias/llamacpp_medicion_2026-12-02.csv`).
13. **Evento 3 de diciembre vs. cierre 4 de diciembre.** No es una contradicción técnica; el video debe estar grabado antes del 3 a las 09:00 y la entrega administrativa puede ser el 4. **Resuelto en `VIABILIDAD.md`.**

---

## 10. Fuentes

Las afirmaciones técnicas del híbrido se sostienen en estas fuentes; la arquitectura las detalla en su sección 13.

| ID | URL | Uso en este documento |
|---|---|---|
| S1 | https://opencode.ai/docs/console/api/inference/ | Endpoint OpenAI, cabecera, `usage.cost` y la restricción de la capa gratuita (403 para clientes externos) |
| S2 | https://opencode.ai/docs/console/models | Modelo `deepseek-v4.1-flash` (DeepSeek V4.1 Flash 1017); precio pay-as-you-go de referencia; para Go, ver S15 |
| S3 | https://opencode.ai/inference/v1/models | Catálogo vivo y capacidades declaradas |
| S4 | https://docs.ollama.com/api/openai-compatibility | Compatibilidad OpenAI de Ollama y nombres de modelo |
| S5 | https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md | `/v1/chat/completions`, `response_format`, tool calling y alias del modelo |
| S6 | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF | Tamaños Q4_K_M, Q5_K_M y Q8_0 de 0.5B |
| S7 | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF | Tamaños Q4_K_M, Q5_K_M y Q8_0 de 1.5B |
| S8 | https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF | Tamaños Q4_K_M, Q5_K_M y Q8_0 de 3B |
| S9 | https://github.com/petayyyy/a733_npu_driver/blob/main/reports/b5-qwen-size-sweep.md | RSS medida en Orange Pi; no es este Ryzen |
| S10 | https://www.amd.com/en/developer/resources/ryzen-ai-software.html | iGPU con ROCm, DirectML o Lemonade |
| S11 | https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html | Matriz ROCm 10.2; esta iGPU no está listada |
| S12 | https://rocm.docs.amd.com/en/develop/about/release-notes.html | Soporte de APUs Ryzen en ROCm 10.2 |
| S13 | https://ryzenai.docs.amd.com/en/latest/gpu/ryzenai_gpu.html | DirectML exige ONNX; no es un GGUF de llama.cpp |
| S14 | https://opencode.ai/data/deepseek/deepseek-v4-1-flash-1017 | Nombre comercial DeepSeek V4.1 Flash 1017 y checkpoint `deepseek/deepseek-v4.1-flash-1017`; el ID de OpenCode sigue siendo `deepseek-v4.1-flash` |
| S15 | https://opencode.ai/docs/console/go | OpenCode Go: USD 10/mes; DeepSeek V4.1 Flash 1017 incluido; base `https://opencode.ai/inference/go`; lista de modelos en `https://opencode.ai/inference/go/v1/models`; para DeepSeek, habilitar región Global en Settings > Privacy; `x-opencode-session`; `opencode.allowance`; retención 0 días |
| S16 | https://opencode.ai/docs/console/harnesses | Base URLs: pay-as-you-go `https://opencode.ai/inference`, Go `https://opencode.ai/inference/go`; OpenAI Chat Completions `/openai/v1/chat/completions`; free solo dentro de OpenCode (403) |

**Fin de UML.**
