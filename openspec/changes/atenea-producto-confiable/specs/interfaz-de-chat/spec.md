# Spec Delta

## Purpose

Define la interfaz de ATENEA como un chat de consulta con fuentes locales del Instituto: mensajes, citas visibles, estado del modo y traza, accesible a 420 px, sin dependencias externas y sin aparentar búsquedas en internet.

## ADDED Requirements

### Requirement: Chat con fuentes locales
La interfaz SHALL presentar la conversación como mensajes del usuario y de ATENEA. Cada respuesta con evidencia SHALL mostrar una tarjeta de cita a partir de `citas`, con documento, título, fragmento y texto.

#### Scenario: Respuesta con cita
- **GIVEN** la interfaz servida por FastAPI y el modo evidencia
- **WHEN** el usuario pregunta «¿Cuánto tarda la emisión de un certificado de estudios?»
- **THEN** aparecen el mensaje del usuario, la respuesta de ATENEA y una tarjeta de cita de D09

### Requirement: Panel «Fuentes del Instituto» alimentado por fuentes[]
El panel «Fuentes del Instituto» SHALL construirse solo con el campo `fuentes` de la respuesta. SHALL distinguir la fuente citada (`citada=true`) de las consultadas, y SHALL mostrarse solo si `fuentes` no está vacío. Nunca SHALL mostrar fuentes que no vengan del backend.

#### Scenario: Panel con fuente citada y consultadas
- **GIVEN** una respuesta con `fuentes` de tres elementos, uno con `citada=true`
- **WHEN** la interfaz la muestra
- **THEN** el panel lista los tres por `doc_id` y título, y marca como citado solo el que tiene `citada=true`

#### Scenario: Abstención sin fuentes
- **GIVEN** el modo evidencia
- **WHEN** el usuario pregunta «¿Cuál es el menú de la cafetería esta semana?»
- **THEN** la respuesta muestra la abstención y su motivo, sin tarjeta de cita y sin panel de fuentes

### Requirement: Sin apariencia de búsqueda web
La interfaz SHALL indicar que busca en «12 documentos locales», con la cifra tomada de `GET /health` y no escrita a mano, y SHALL NOT mostrar textos, iconos o enlaces que sugieran búsqueda en internet. SHALL NOT mostrar resultados de ejemplo ni fuentes que no vengan de la respuesta del backend.

#### Scenario: Indicador del corpus
- **GIVEN** `GET /health` con `recuperacion.documentos=12`
- **WHEN** carga la página
- **THEN** la interfaz muestra «12 documentos locales» y ningún texto que mencione la web o internet como fuente

### Requirement: Recursos solo locales
La interfaz SHALL construirse con Astro y TypeScript estricto, con salida estática servida por FastAPI, y SHALL NOT cargar scripts, hojas de estilo, fuentes ni imágenes desde otro origen. SHALL NOT incorporar Angular, React ni otro framework de interfaz.

#### Scenario: Peticiones de red al cargar
- **GIVEN** la página servida en `http://127.0.0.1:<puerto>/`
- **WHEN** se registran las peticiones de red de la carga
- **THEN** todas van al mismo origen y la consola no muestra errores de política de seguridad de contenido

### Requirement: Estado vacío con preguntas sugeridas
Sin mensajes, la interfaz SHALL mostrar un estado vacío con preguntas sugeridas, incluida «¿Qué puedo preguntar?». Elegir una sugerencia SHALL enviarla en modo auto; los escenarios del Demo Day SHALL enviarse en modo evidencia.

#### Scenario: Primera carga
- **GIVEN** la página recién cargada
- **WHEN** no hay mensajes
- **THEN** se ven al menos tres sugerencias, una de ellas «¿Qué puedo preguntar?», y ninguna fuente

### Requirement: Intención de sugerencias por reglas
Los mensajes «¿Qué puedo preguntar?», «¿Qué preguntas puedo hacer?», «dame ejemplos» y «no sé qué preguntar», con o sin tildes y signos, SHALL resolverse por reglas con una lista fija de preguntas de ejemplo respondibles por el corpus, sin recuperación ni llamada a modelos, en ambos modos.

#### Scenario: Variantes de la intención
- **GIVEN** cualquiera de los cuatro mensajes, en modo evidencia o abierto
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `proveedor="reglas"`, `abstenida=false` y `citas=[]`, y la traza no tiene recuperaciones ni inferencias

#### Scenario: Ejemplos respondibles
- **GIVEN** la respuesta a «dame ejemplos»
- **WHEN** se envía cada pregunta de ejemplo en modo evidencia
- **THEN** cada una obtiene una respuesta con cita

#### Scenario: La intención no captura preguntas reales
- **GIVEN** el mensaje «¿Qué puedo preguntar sobre la homologación?»
- **WHEN** se envía `POST /chat` en modo evidencia
- **THEN** el mensaje se trata como consulta documental y no recibe la lista fija

### Requirement: Estado del modo, carga y traza visibles
La interfaz SHALL mostrar en todo momento el modo activo, un estado de carga mientras espera al backend y, por cada respuesta, el proveedor, el modelo, la latencia, el modo y un acceso a la traza de esa consulta. SHALL NOT mostrar la clave, la URL del proveedor ni la sesión.

#### Scenario: Consulta en curso
- **GIVEN** una consulta enviada
- **WHEN** el backend aún no responde
- **THEN** se ve un indicador de carga, el área de consulta tiene `aria-busy="true"` y los botones de envío están deshabilitados

### Requirement: Accesibilidad a 420 px
La interfaz SHALL funcionar a 420 px de ancho sin desplazamiento horizontal, SHALL poder usarse solo con teclado y SHALL anunciar las respuestas nuevas a lectores de pantalla, moviendo el foco a la respuesta.

#### Scenario: Ancho de 420 px
- **GIVEN** una ventana de 420 x 900 px
- **WHEN** se muestra una respuesta con cita y traza
- **THEN** `document.documentElement.scrollWidth` no supera el ancho de la ventana

#### Scenario: Uso solo con teclado
- **GIVEN** la página cargada
- **WHEN** el usuario usa Tab, Espacio y Enter para activar el modo, escribir, enviar y abrir la traza
- **THEN** todas las acciones se completan, el foco es visible y, tras responder, el foco pasa al encabezado de la respuesta

### Requirement: Búsqueda web fuera de alcance
La interfaz y el backend SHALL NOT ofrecer búsqueda web. Incorporarla SHALL requerir otra propuesta que defina consentimiento explícito, citas de la web distinguibles de las del Instituto y comportamiento sin conexión.

#### Scenario: Pregunta que pide buscar en internet
- **GIVEN** el modo evidencia
- **WHEN** el usuario escribe «búscalo en internet: ¿cuándo abre la biblioteca nacional?»
- **THEN** no se hace ninguna petición a internet y la respuesta es la abstención o una respuesta con cita del corpus

### Requirement: Selector de modo Auto, Evidencia y Abierto
La interfaz SHALL ofrecer un selector de modo con «Auto», «Evidencia» y «Abierto», operable con teclado, con «Auto» elegido por defecto. Cada mensaje SHALL enviarse con el modo elegido.

#### Scenario: Primera carga
- **GIVEN** la página recién cargada
- **WHEN** el usuario escribe «Hola» y lo envía
- **THEN** la petición lleva `modo="auto"` y la respuesta muestra «modo: auto»

#### Scenario: Selector deshabilitado durante la carga
- **GIVEN** una consulta en curso
- **WHEN** el backend aún no responde
- **THEN** las tres opciones del selector están deshabilitadas

### Requirement: Motivo real del proveedor visible
La interfaz SHALL mostrar el motivo real cuando una respuesta general no sale o sale de un segundo proveedor:
- «El modelo local respondió, pero no pasó el filtro (señal: X)» para `local_rechazado`;
- «DeepSeek no respondió (código)» para `remoto_error`;
- «Ningún modelo estaba disponible» solo para `no_disponible`.

La etiqueta «sin evidencia documental» SHALL aparecer solo en respuestas generales válidas (`local_ok` o `remoto_ok`).

#### Scenario: Local rechazado
- **GIVEN** una respuesta con `desenlace="local_rechazado"` y `motivo_proveedor="local_rechazado:no_responde"`
- **WHEN** la interfaz la muestra
- **THEN** se ve «El modelo local respondió, pero no pasó el filtro (señal: no_responde).», el modelo local en la línea de metadatos y nunca «modelo no disponible»

#### Scenario: Respuesta general válida
- **GIVEN** una respuesta con `desenlace="local_ok"` y `sin_evidencia=true`
- **WHEN** la interfaz la muestra
- **THEN** se ve «Local · sin evidencia documental.», sin tarjeta de cita ni panel de fuentes
