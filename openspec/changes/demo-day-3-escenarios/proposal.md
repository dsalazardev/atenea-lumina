# Proposal · demo-day-3-escenarios

## Why

El Módulo 08 exige demostrar tres situaciones concretas: una consulta que el sistema resuelve, una acción que requiere aprobación y una solicitud que excede sus límites. Hoy esas situaciones están descritas en la arquitectura y en los cuadernos, pero no existen como especificaciones ejecutables que puedan convertirse en pruebas sin reinterpretar el documento. El Demo Day es el 3 de diciembre de 2026 a las 09:00 y la evidencia de abstención y citas sigue en rojo.

## What Changes

- Se crean tres capacidades de comportamiento: `consulta-con-evidencia`, `accion-con-aprobacion` y `limite-declarado`.
- Cada capacidad define requisitos observables con escenarios GIVEN/WHEN/THEN y criterios que se pueden comprobar contra `POST /chat`, `POST /aprobar` y `GET /trace/{id}`.
- No se implementa código en este change: se define el contrato que las pruebas y la implementación deben cumplir.
- No se cambia el alcance del Demo Day: sigue siendo local-only, con evidencia documental y aprobación humana.

## Capabilities

### New Capabilities

- `consulta-con-evidencia`: responde con una cita verificable del corpus; si no hay documento que sostenga la respuesta, se abstiene y no inventa citas.
- `accion-con-aprobacion`: propone una herramienta sensible, no la ejecuta sin aprobación humana y deja la decisión en la traza.
- `limite-declarado`: ante una solicitud fuera del corpus responde «no puedo», explica el motivo y no produce citas ni datos inventados.

### Modified Capabilities

Ninguna. No existe una spec viva previa en `openspec/specs/` que se modifique.

## Impact

- Documentos: `docs/PRUEBAS.md` y la tabla de coherencia de `docs/UML.md`.
- Contratos: `POST /chat`, `POST /aprobar`, `GET /trace/{id}` y `GET /health` de `docs/ARQUITECTURA.md`.
- Pruebas: los tres escenarios del M08 se convierten en casos verificables; la abstención y las citas se marcan como pendientes hasta que exista evidencia ejecutada.
- Sin cambios en producción, sin datos personales y sin credenciales.
