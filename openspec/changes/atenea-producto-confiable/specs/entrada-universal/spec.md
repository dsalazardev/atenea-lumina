# Spec Delta

## Purpose

Define cómo ATENEA acepta y clasifica cualquier mensaje no vacío antes del RAG, para comportarse como un chat: los saludos y frases corrientes se resuelven por reglas, las preguntas generales van al router de modelos y solo las preguntas del Instituto pasan por documentos, gate y abstención. Ningún mensaje termina en una abstención documental solo porque no se reconoce.

## ADDED Requirements

### Requirement: Validación de la entrada
`POST /chat` SHALL aceptar cualquier mensaje no vacío de hasta 500 caracteres. Un mensaje vacío o solo con espacios SHALL devolver 400 con `codigo="mensaje_vacio"`. Uno de más de 500 caracteres SHALL devolver 400 con `codigo="mensaje_largo"`.

#### Scenario: Mensaje vacío
- **GIVEN** el modo auto
- **WHEN** se envía `POST /chat` con `mensaje="   "`
- **THEN** la respuesta es 400 con `codigo="mensaje_vacio"`

#### Scenario: Mensaje largo
- **GIVEN** el modo auto
- **WHEN** se envía un mensaje de 501 caracteres
- **THEN** la respuesta es 400 con `codigo="mensaje_largo"`

### Requirement: Orden de clasificación
Todo mensaje válido SHALL clasificarse por reglas antes del RAG, en este orden: sugerencias, correo, cálculo, cortesía, internet, aclaración y consulta. La consulta SHALL clasificarse después como institucional (algún término en común con el corpus, medido sin datos personales) o general.

#### Scenario: Saludo seguido de una pregunta de costo
- **GIVEN** el modo auto
- **WHEN** se envía «hola, ¿cuánto cuesta homologar?»
- **THEN** el mensaje se trata como consulta institucional, sin el saludo como término de búsqueda: va al RAG y termina en la abstención documental, no en un saludo

#### Scenario: Traza de la clasificación
- **GIVEN** el modo auto
- **WHEN** se envía «¿Cuál es la capital de Francia?» y se consulta su traza
- **THEN** el paso `enrutar` registra la ruta, la intención y el modo sin el texto crudo, y el paso `clasificar` registra `general`

#### Scenario: Correo antes que cortesía
- **GIVEN** cualquier modo
- **WHEN** se envía «Envía un correo a secretaria@horizonte.example con el asunto: Prueba.»
- **THEN** la intención es `redactar_correo` y la respuesta requiere aprobación

### Requirement: Saludos y cortesía tolerantes, por reglas
Los saludos y frases de cortesía SHALL reconocerse por reglas, con letras repetidas, mayúsculas, tildes y signos opcionales. Esto incluye «Hola», «Holaa», «Holaaa», «Holi», «Buenas», «Buenasss», «Hey», «Buenos días», «Buenas tardes», «Buenas noches», «¿Qué puedes hacer?», «Gracias» y «Adiós». SHALL responderse con `proveedor="reglas"`, `abstenida=false`, `citas=[]` y `desenlace="reglas"`, sin BM25, gate, router ni modelo. La señal de calidad `no_responde` SHALL NOT aplicarse a estas respuestas.

#### Scenario: Variantes de saludo
- **GIVEN** cualquiera de los modos auto, evidencia o abierto
- **WHEN** se envía «Holaaa», «Holi» o «Buenasss»
- **THEN** la intención es `saludo`, `proveedor="reglas"`, y la traza no tiene recuperaciones ni inferencias

#### Scenario: Capacidades
- **GIVEN** el modo auto
- **WHEN** se envía «¿Qué puedes hacer?»
- **THEN** la intención es `capacidades`, por reglas, y la respuesta lista lo que ATENEA puede hacer, sin prometer búsqueda web

### Requirement: Sugerencias por reglas
«¿Qué puedo preguntar?», «¿Qué preguntas puedo hacer?», «Dame ejemplos» y «No sé qué preguntar», con o sin letras repetidas, SHALL devolver por reglas la lista fija de ejemplos del núcleo, con `intencion="sugerencias"`, en los tres modos.

#### Scenario: ¿Qué puedo preguntar?
- **GIVEN** el modo auto
- **WHEN** se envía «¿Qué puedo preguntar?»
- **THEN** la intención es `sugerencias`, `proveedor="reglas"`, y la traza no tiene recuperaciones ni inferencias

### Requirement: Aclaración en vez de abstención documental
Un mensaje sin letras, o cuyas palabras son todas tecleo al azar (sin vocales, o con cuatro letras seguidas de una fila del teclado), SHALL recibir por reglas la respuesta de aclaración, con `intencion="aclaracion"`, `abstenida=false` y `motivo_abstencion=null`. SHALL NOT recibir la abstención documental.

#### Scenario: asdf
- **GIVEN** cualquiera de los modos auto, evidencia o abierto
- **WHEN** se envía «asdf»
- **THEN** la respuesta es la aclaración, con `abstenida=false`, sin recuperaciones ni inferencias

#### Scenario: Solo signos
- **GIVEN** el modo auto
- **WHEN** se envía «???»
- **THEN** la respuesta es la aclaración

### Requirement: Internet como límite declarado
Una petición de buscar en internet, Google, la web o en línea SHALL recibir por reglas el límite declarado `motivo_abstencion="sin_busqueda_web"`, con `proveedor="reglas"` y `desenlace="limite"`. SHALL NOT hacerse ninguna búsqueda web ni llamarse a ningún modelo. Una pregunta sobre internet, como «¿Qué es internet?», SHALL tratarse como consulta.

#### Scenario: Búscalo en internet
- **GIVEN** cualquiera de los modos auto, evidencia o abierto
- **WHEN** se envía «Búscalo en internet»
- **THEN** la respuesta dice que ATENEA no puede buscar en internet, con `motivo_abstencion="sin_busqueda_web"`, sin recuperaciones ni inferencias

### Requirement: Consulta general en modo auto
En modo `auto`, una consulta general SHALL responderse con el router de modelos, con `intencion="abierto"`, `sin_evidencia=true`, `citas=[]` y `fuentes=[]`. Una consulta institucional SHALL ir al RAG con gate y abstenerse si no hay evidencia. En modo `evidencia`, toda consulta SHALL ir al RAG, como hasta ahora.

#### Scenario: Capital de Francia en auto
- **GIVEN** el modo auto y un modelo local que responde «La capital de Francia es París.»
- **WHEN** se envía «¿Cuál es la capital de Francia?»
- **THEN** la respuesta tiene `intencion="abierto"`, `sin_evidencia=true`, `citas=[]`, `desenlace="local_ok"` y la traza no tiene recuperaciones

#### Scenario: Costo de homologar en auto
- **GIVEN** el modo auto
- **WHEN** se envía «¿Cuánto cuesta homologar?»
- **THEN** la respuesta es la abstención documental, con recuperaciones en la traza y sin inferencias

#### Scenario: Capital de Francia en evidencia
- **GIVEN** el modo evidencia
- **WHEN** se envía «¿Cuál es la capital de Francia?»
- **THEN** la respuesta es la abstención documental y no se llama a ningún modelo general
