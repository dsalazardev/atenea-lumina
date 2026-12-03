# Spec Delta

## Purpose

Define el modo abierto de ATENEA: una respuesta general, marcada como sin evidencia documental, que el usuario activa a propósito. Puede producirla el modelo local o el remoto según el router, y nunca suple un dato del Instituto. No es un chatbot general.

## ADDED Requirements

### Requirement: Modo por defecto
El modo de cada consulta SHALL ser `evidencia` si la petición no indica `modo`, para mantener los 9 casos del Demo Day. La interfaz SHALL iniciar en el modo `auto` del selector, también al recargar la página. Solo una acción explícita del usuario SHALL elegir `abierto`.

#### Scenario: Petición sin modo
- **GIVEN** una petición `POST /chat` sin el campo `modo` y la pregunta «¿Cuál es la capital de Francia?»
- **WHEN** se envía
- **THEN** la respuesta es la abstención, con `sin_evidencia=false`, `citas=[]` y `fuentes=[]`

#### Scenario: Recarga de la página con el modo abierto elegido
- **GIVEN** la interfaz con el modo «Abierto» elegido
- **WHEN** el usuario recarga la página
- **THEN** el selector vuelve a «Auto» y el aviso describe el modo Auto

### Requirement: Proveedor según el router
La respuesta general del modo abierto SHALL producirla el proveedor que elija el router: `local_only` usa el local; `auto` usa el local o el remoto según el presupuesto de tokens y las señales de calidad; `remote_only` usa solo el remoto. El remoto SHALL recibir solo el prompt de sistema general y la pregunta enmascarada.

#### Scenario: Remoto en modo abierto con remote_only
- **GIVEN** `remote_only`, el remoto configurado contra un servidor falso que responde «La fotosíntesis convierte luz en energía química.»
- **WHEN** el usuario pregunta «¿Qué es la fotosíntesis?» en modo abierto
- **THEN** la respuesta tiene `proveedor="remoto"`, `modelo` igual a `ATENEA_REMOTE_MODEL`, `sin_evidencia=true`, `citas=[]` y `fuentes=[]`

#### Scenario: Local en modo abierto con local_only
- **GIVEN** `local_only` y el modelo local disponible
- **WHEN** el usuario pregunta «¿Qué es la fotosíntesis?» en modo abierto
- **THEN** la respuesta tiene `proveedor="local"` y no se hace ninguna petición al remoto

### Requirement: Etiqueta sin evidencia documental
Toda respuesta del modo abierto producida sin fragmento SHALL devolver `sin_evidencia=true`. La interfaz SHALL mostrar «sin evidencia documental» junto al tipo de proveedor («DeepSeek (remoto)» o «Local») y el modelo, y nunca SHALL mostrar la clave, la URL ni la sesión del proveedor.

#### Scenario: Respuesta remota etiquetada
- **GIVEN** el modo abierto activado y una respuesta con `proveedor="remoto"`
- **WHEN** la interfaz la muestra
- **THEN** se ve «DeepSeek (remoto) · sin evidencia documental», el nombre del modelo y ninguna tarjeta de cita

### Requirement: Bloqueo de temas del Instituto
Una pregunta que comparte al menos un término con el corpus (medido sin datos personales) es institucional y SHALL NOT llegar a ningún modelo general, local o remoto. En modo `abierto` SHALL recibir el límite declarado `motivo_abstencion="tema_institucional"`, por reglas y sin documentos. En modo `auto` SHALL ir al RAG con gate, como en modo evidencia, y abstenerse si no hay evidencia.

#### Scenario: Servicio del Instituto en modo abierto
- **GIVEN** el modo abierto, `auto` en el router y la pregunta «¿Cuál es el horario del gimnasio?»
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta es el límite declarado con `motivo_abstencion="tema_institucional"`, `proveedor="reglas"` y `citas=[]`, y la traza no registra ninguna inferencia local ni remota

#### Scenario: Costo que los documentos no contienen, en modo auto
- **GIVEN** el modo auto y la pregunta «¿Cuánto cuesta homologar?»
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta es la abstención documental, con recuperaciones en la traza, sin inferencias y sin ninguna cifra

### Requirement: Mensaje controlado cuando no hay respuesta válida
Si ningún proveedor permitido produce una salida válida, la respuesta general SHALL ser «No pude generar una respuesta válida ahora.», con `sin_evidencia=true` y `citas=[]`. `proveedor`, `modelo`, `motivo_proveedor` y `desenlace` SHALL describir el último intento tal como fue; `modelo="no_disponible"` SHALL usarse solo si el proveedor no estaba disponible o configurado. El texto SHALL NOT nombrar un proveedor ni inventar una respuesta.

#### Scenario: Modelo local apagado y remoto deshabilitado
- **GIVEN** `ATENEA_LLM_ENABLED=false` y `ATENEA_ROUTER_MODE=local_only`
- **WHEN** se envía «¿Cuál es la capital de Francia?» en modo abierto
- **THEN** la respuesta es «No pude generar una respuesta válida ahora.» con `modelo="no_disponible"` y `desenlace="no_disponible"`

#### Scenario: El local respondió pero no pasó el filtro
- **GIVEN** `local_only` y un local que contesta «Hola, ¿en qué puedo ayudarte hoy?» a «¿Cuál es la capital de Francia?»
- **WHEN** se envía la pregunta en modo auto
- **THEN** la respuesta es el mensaje controlado con `proveedor="local"`, el nombre del modelo local, `motivo_proveedor="local_rechazado:no_responde"` y `desenlace="local_rechazado"`, no `modelo="no_disponible"`

#### Scenario: remote_only con el remoto caído
- **GIVEN** `remote_only`, un servidor falso que responde 503 y el modelo local disponible
- **WHEN** se envía «¿Qué es la fotosíntesis?» en modo abierto
- **THEN** la respuesta es el mensaje controlado con `proveedor="remoto"`, el modelo remoto y `motivo_proveedor="remoto_error"`, y el local no se llama

### Requirement: Alcance limitado, no un chatbot general
El modo abierto SHALL responder en dos o tres oraciones a preguntas generales fuera del corpus, sin memoria entre turnos, sin herramientas, sin navegación web y sin citas. Cortesía, cálculo, correo, sugerencias, aclaración y peticiones de internet SHALL seguir resolviéndose por reglas en los tres modos.

#### Scenario: Sugerencia de preguntas en modo abierto
- **GIVEN** el modo abierto activado y `remote_only`
- **WHEN** el usuario escribe «¿Qué puedo preguntar?»
- **THEN** la respuesta llega por reglas, con `proveedor="reglas"`, y la traza no registra ninguna inferencia

#### Scenario: Sin memoria entre turnos
- **GIVEN** una primera pregunta en modo abierto sobre París
- **WHEN** el usuario pregunta a continuación «¿y cuántos habitantes tiene?»
- **THEN** la segunda petición al proveedor contiene solo la segunda pregunta y el prompt de sistema, sin la primera

### Requirement: Datos personales enmascarados, no bloqueados
Cuando el modo abierto use el remoto, la pregunta SHALL enviarse con los datos personales enmascarados según el router (correo, teléfono, documento, dirección y nombres detectables). SHALL NOT bloquearse el remoto por contener datos personales. La traza SHALL guardar solo la versión enmascarada.

#### Scenario: Pregunta con datos ficticios
- **GIVEN** `remote_only`, un servidor falso y la pregunta ficticia «Mi correo es ana@ejemplo.test y mi número es 300 555 0199; ¿qué es la fotosíntesis?»
- **WHEN** se envía en modo abierto
- **THEN** la petición se envía, el cuerpo contiene `[correo]` y `[telefono]` y no contiene `ana@ejemplo.test` ni `300 555 0199`
