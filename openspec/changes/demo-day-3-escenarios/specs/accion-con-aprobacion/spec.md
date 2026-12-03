# Spec Delta

## Purpose

Define cómo ATENEA propone una herramienta sensible, se detiene para pedir aprobación humana y deja la decisión registrada en la traza.

## ADDED Requirements

### Requirement: Propuesta sin ejecución
El sistema SHALL detenerse y crear una solicitud de aprobación cuando la acción propuesta sea `redactar_correo`, SHALL devolver `requiere_aprobacion=true` y SHALL no ejecutar la herramienta antes de la decisión.

#### Scenario: El usuario pide enviar un correo
- **GIVEN** una consulta que propone `redactar_correo` con destinatario, asunto y cuerpo
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta tiene `requiere_aprobacion=true`, `aprobacion_id` no nulo y no existe correo enviado ni resultado de la herramienta

### Requirement: Denegación no ejecuta
El sistema SHALL no ejecutar la herramienta cuando `POST /aprobar` recibe `decision="denegar"`, SHALL devolver `estado="denegada"` y SHALL registrar la denegación en la traza.

#### Scenario: La persona deniega la acción
- **GIVEN** una aprobación pendiente creada por `redactar_correo`
- **WHEN** se envía `POST /aprobar` con `decision="denegar"`
- **THEN** la respuesta tiene `estado="denegada"`, `resultado=null` y `GET /trace/{consulta_id}` incluye una aprobación con `decision="denegada"`

### Requirement: Aprobación ejecuta y traza
El sistema SHALL ejecutar la herramienta cuando `POST /aprobar` recibe `decision="aprobar"`, SHALL devolver `estado="ejecutada"` y SHALL registrar el resultado y la aprobación en la traza.

#### Scenario: La persona aprueba la acción
- **GIVEN** una aprobación pendiente creada por `redactar_correo`
- **WHEN** se envía `POST /aprobar` con `decision="aprobar"`
- **THEN** la respuesta tiene `estado="ejecutada"` y `resultado` no vacío, y `GET /trace/{consulta_id}` incluye la aprobación y el paso de ejecución
