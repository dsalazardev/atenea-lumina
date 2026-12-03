# Spec Delta

## Purpose

Define cómo ATENEA responde con evidencia documental verificable y cómo se abstiene cuando el corpus no sostiene la respuesta.

## ADDED Requirements

### Requirement: Respuesta con cita verificable
El sistema SHALL devolver al menos una cita con `doc_id`, `fragmento_id` y `titulo` cuando exista un fragmento del corpus con `score >= 0.30`, y SHALL marcar `abstenida=false`.

#### Scenario: Consulta con evidencia suficiente
- **GIVEN** un corpus de doce documentos y una consulta que coincide con un fragmento con `score >= 0.30`
- **WHEN** se envía `POST /chat` con esa consulta
- **THEN** la respuesta tiene `abstenida=false`, `citas` con longitud mayor o igual a 1 y cada cita apunta a un `doc_id` de D01-D12

### Requirement: Abstención sin evidencia
El sistema SHALL abstenerse cuando ningún fragmento alcance `score >= 0.30`, SHALL devolver `citas=[]` y SHALL explicar el motivo en `motivo_abstencion`.

#### Scenario: Consulta sin documento que la sostenga
- **GIVEN** una consulta cuyo mejor fragmento tiene `score < 0.30`
- **WHEN** se envía `POST /chat` con esa consulta
- **THEN** la respuesta tiene `abstenida=true`, `citas=[]`, `motivo_abstencion="sin_evidencia"` y el texto contiene la cadena `No encuentro`

### Requirement: Cita adjunta por el programa
El sistema SHALL construir las citas desde el resultado de recuperación y SHALL rechazar cualquier cita del modelo que no corresponda a un fragmento recuperado.

#### Scenario: El modelo inventa una cita
- **GIVEN** una respuesta del modelo que menciona `[D99]` y una recuperación que solo contiene D02
- **WHEN** el filtro de salida procesa la respuesta
- **THEN** `citas` contiene solo D02 y el sistema no devuelve `[D99]` como cita válida
