# Design · demo-day-3-escenarios

## Contexto

Las tres capacidades describen el comportamiento que el M08 pide demostrar. La arquitectura ya define los contratos `POST /chat`, `POST /aprobar`, `GET /trace/{id}` y `GET /health`; este change no cambia la arquitectura, la hace comprobable.

## Decisiones

1. **Una capacidad por escenario.** Cada capacidad tiene requisitos observables y escenarios GIVEN/WHEN/THEN que se pueden convertir en pruebas de API o de cuaderno.
2. **La cita la adjunta el programa.** El modelo no es la fuente de verdad de la cita; el filtro toma `doc_id` y `fragmento_id` del resultado de recuperación.
3. **La aprobación vive en el estado.** `redactar_correo` no se ejecuta hasta que `POST /aprobar` devuelve `aprobar`; la denegación también se registra.
4. **La abstención es explícita.** Si no hay fragmento con `score >= 0.30`, la respuesta es `abstenida=true`, `citas=[]` y `motivo_abstencion="sin_evidencia"`.
5. **Los casos rojos se declaran.** La abstención 4/4 y las citas 0/12 de las misiones anteriores no se maquillan: son la línea base que las pruebas deben mejorar o dejar documentada.

## Riesgos

- El modelo local puede producir una respuesta sin cita; el filtro debe rechazarla y abstenerse.
- Una aprobación pendiente puede quedar sin decisión; la política por defecto es denegar.
- Una pregunta fuera del corpus puede recibir una respuesta plausible; el gate de evidencia debe ejecutarse antes del modelo.

## Fuera de alcance

No se implementa una interfaz nueva, no se cambia el modelo y no se añaden datos reales. El change define comportamiento y pruebas; la implementación se hace en el backend mínimo del Demo Day.
