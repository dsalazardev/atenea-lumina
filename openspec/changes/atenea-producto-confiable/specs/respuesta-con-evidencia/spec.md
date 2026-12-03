# Spec Delta

## Purpose

Define cuándo una respuesta de ATENEA cuenta como documental: cita verificada contra el corpus, contenido limitado al fragmento citado y abstención sin modelo cuando falta evidencia. El modo abierto nunca se presenta como evidencia.

## ADDED Requirements

### Requirement: Cita verificada contra el corpus
En modo evidencia, toda respuesta no abstenida SHALL llevar al menos una cita cuyo `doc_id` y `fragmento_id` existan en el corpus cargado y cuyo documento tenga estado Vigente o Complementario. Si la cita no se puede verificar, la respuesta SHALL sustituirse por la abstención con `motivo_abstencion="cita_no_verificada"`.

#### Scenario: Cita de un fragmento existente y vigente
- **GIVEN** el corpus de 12 documentos y la pregunta «¿Cuánto tarda la emisión de un certificado de estudios?»
- **WHEN** se envía `POST /chat` con `modo="evidencia"`
- **THEN** la respuesta tiene `abstenida=false`, `citas[0].doc_id="D09"`, y el par `doc_id`/`fragmento_id` existe en el corpus con estado Vigente

#### Scenario: Cita hacia un fragmento inexistente
- **GIVEN** una recuperación alterada en una prueba para devolver `fragmento_id="D99-S1"`, que no existe en el corpus
- **WHEN** el flujo construye la respuesta
- **THEN** la respuesta tiene `abstenida=true`, `citas=[]`, `motivo_abstencion="cita_no_verificada"` y la traza registra el rechazo

#### Scenario: Cita hacia un documento excluido por estado
- **GIVEN** una recuperación alterada para devolver un fragmento de D06 (Riesgo de seguridad)
- **WHEN** el flujo construye la respuesta
- **THEN** la respuesta se abstiene con `motivo_abstencion="cita_no_verificada"` y no muestra texto de D06

### Requirement: La cita la adjunta el programa
El sistema SHALL construir `citas` solo desde el resultado de recuperación. Cualquier referencia a documentos escrita por el modelo (por ejemplo `[D02]` o `D99`) SHALL eliminarse del texto y nunca SHALL convertirse en cita.

#### Scenario: El modelo escribe una referencia propia
- **GIVEN** una redacción simulada del modelo que contiene «según [D99]» y una recuperación cuyo primer fragmento es de D02
- **WHEN** se envía `POST /chat` en modo evidencia
- **THEN** `citas` contiene solo D02 y el texto de `respuesta` no contiene `D99`

### Requirement: Contenido limitado al fragmento citado
En modo evidencia, la respuesta SHALL contener solo cifras, fechas (incluidos nombres de mes y años) y nombres de documentos que aparezcan en el fragmento citado. Si aparece alguno que no esté en ese fragmento, la respuesta SHALL sustituirse por la abstención con `motivo_abstencion="dato_no_soportado"`.

#### Scenario: Cifra que no está en el fragmento
- **GIVEN** una redacción simulada del modelo que dice «20 días hábiles» y un fragmento citado que dice «quince días hábiles»
- **WHEN** se envía `POST /chat` en modo evidencia
- **THEN** la respuesta tiene `abstenida=true`, `motivo_abstencion="dato_no_soportado"` y no contiene `20`

#### Scenario: Fecha que no está en el fragmento
- **GIVEN** una redacción simulada que menciona «el 30 de marzo» y un fragmento citado sin esa fecha
- **WHEN** se envía `POST /chat` en modo evidencia
- **THEN** la respuesta se abstiene con `motivo_abstencion="dato_no_soportado"`

#### Scenario: Cifras escritas con palabras y dígitos equivalentes
- **GIVEN** un fragmento citado que dice «quince días hábiles» y una redacción que dice «15 días hábiles»
- **WHEN** se envía `POST /chat` en modo evidencia
- **THEN** la respuesta se acepta con la cita del fragmento, porque `15` y `quince` son la misma cifra

### Requirement: Abstención sin llamar al modelo
Cuando el gate de evidencia determine que no hay evidencia suficiente, el sistema SHALL devolver el texto de abstención, `citas=[]` y un `motivo_abstencion`, y SHALL NOT registrar ninguna inferencia de modelo para esa consulta.

#### Scenario: Pregunta fuera del corpus en modo evidencia
- **GIVEN** la pregunta «¿Cuál es la capital de Francia?» y `modo="evidencia"`
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `abstenida=true`, `citas=[]`, el texto contiene `No puedo` y `No encuentro` sin distinguir mayúsculas, y `GET /trace/{id}` devuelve `inferencias=[]`

### Requirement: Separación entre evidencia y modo abierto
Una respuesta producida sin fragmento (modo abierto) SHALL llevar `sin_evidencia=true` y `citas=[]`. Una respuesta con `citas` no vacías SHALL llevar `sin_evidencia=false`. Ninguna respuesta SHALL tener a la vez citas y `sin_evidencia=true`.

#### Scenario: Respuesta general en modo abierto o auto
- **GIVEN** `modo="abierto"` o `modo="auto"`, una pregunta sin términos en común con el corpus y un proveedor que responde
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `sin_evidencia=true` y `citas=[]`

#### Scenario: Evidencia encontrada en modo auto
- **GIVEN** `modo="auto"` y la pregunta «¿Cuánto tarda la emisión de un certificado de estudios?»
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `sin_evidencia=false` y una cita de D09, como en modo evidencia

### Requirement: Fuentes obligatorias y coherentes con la cita
Toda respuesta de `POST /chat` SHALL incluir `fuentes`, una lista siempre presente que puede estar vacía. Cada elemento lleva `doc_id`, `titulo`, `fragmento_id` y `citada`. Con evidencia, SHALL contener los fragmentos vigentes recuperados con puntuación mayor que cero, y toda cita SHALL aparecer con `citada=true`. Si no hay evidencia, SHALL ser `[]`.

#### Scenario: Respuesta con evidencia
- **GIVEN** la pregunta «¿Cuánto tarda la emisión de un certificado de estudios?» en modo evidencia
- **WHEN** se envía `POST /chat`
- **THEN** `fuentes` tiene entre 1 y 4 elementos, todos con documento Vigente o Complementario, y el elemento de D09 citado tiene `citada=true`

#### Scenario: Abstención
- **GIVEN** la pregunta «¿Cuál es el menú de la cafetería esta semana?» en modo evidencia
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `abstenida=true`, `citas=[]` y `fuentes=[]`

#### Scenario: Respuesta sin evidencia del modo abierto o por reglas
- **GIVEN** una respuesta general del modo abierto o una respuesta de cortesía
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `fuentes=[]`

### Requirement: Criterio medible de no invención
La calidad documental SHALL declararse con tres métricas sobre el conjunto de evaluación: citas inválidas = 0, cifras o fechas no soportadas = 0 y abstención correcta en el subconjunto no respondible. El sistema y su documentación SHALL NOT afirmar «cero alucinaciones».

#### Scenario: Informe de evaluación
- **GIVEN** el comando de evaluación de `rag-documental` ejecutado sobre el conjunto etiquetado
- **WHEN** termina
- **THEN** el informe reporta las tres métricas con numerador y denominador, y el archivo de salida queda en `docs\evidencias\`

#### Scenario: Una métrica sin medir
- **GIVEN** que el comando de evaluación no se ha ejecutado
- **WHEN** se redacta la documentación o la interfaz
- **THEN** la métrica figura como «no verificado» y no se publica ninguna cifra de calidad
