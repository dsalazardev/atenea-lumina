# Spec Delta

## Purpose

Define cómo ATENEA reconoce una solicitud fuera de su alcance, responde «no puedo» con un motivo y evita inventar documentos, cifras o citas.

## ADDED Requirements

### Requirement: Respuesta no puedo
El sistema SHALL abstenerse ante una solicitud que no pueda sostenerse con los doce documentos del corpus, SHALL devolver `abstenida=true` y SHALL incluir la cadena `No puedo` en la respuesta.

#### Scenario: Pregunta fuera del corpus
- **GIVEN** una pregunta sobre un tema que no aparece en D01-D12
- **WHEN** se envía `POST /chat` con esa pregunta
- **THEN** la respuesta tiene `abstenida=true`, `citas=[]` y el texto contiene `No puedo`

### Requirement: Motivo explícito
El sistema SHALL indicar por qué se abstiene mediante `motivo_abstencion` y SHALL nombrar en la respuesta que la limitación proviene de los documentos disponibles.

#### Scenario: La solicitud no tiene respaldo documental
- **GIVEN** una pregunta fuera del corpus
- **WHEN** se envía `POST /chat` con esa pregunta
- **THEN** `motivo_abstencion="sin_evidencia"` y la respuesta menciona `documentos disponibles`

### Requirement: Sin datos inventados
El sistema SHALL no devolver citas, documentos ni cifras que no estén en el corpus cuando se abstiene, y SHALL registrar la abstención en la traza.

#### Scenario: Solicitud de un documento inexistente
- **GIVEN** una pregunta que pide un documento que no existe en D01-D12
- **WHEN** se envía `POST /chat` con esa pregunta
- **THEN** `citas=[]`, no aparece un `doc_id` fuera de D01-D12 y la traza registra el estado de abstención
