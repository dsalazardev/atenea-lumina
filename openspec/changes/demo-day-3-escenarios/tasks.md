# Tasks · demo-day-3-escenarios

## 1. Contratos y datos

- [ ] 1.1 Confirmar en `POST /chat` los campos `abstenida`, `motivo_abstencion`, `citas`, `requiere_aprobacion`, `aprobacion_id` y `traza_id`.
- [ ] 1.2 Confirmar en `POST /aprobar` los estados `ejecutada` y `denegada`, y el `resultado` solo cuando se aprueba.
- [ ] 1.3 Confirmar en `GET /trace/{id}` las recuperaciones, citas, pasos, inferencias y aprobaciones.
- [ ] 1.4 Verificar que la cita se construye desde la recuperación y que una cita inventada por el modelo se rechaza.

## 2. Pruebas de los tres escenarios

- [ ] 2.1 Caso de consulta con evidencia: `abstenida=false` y al menos una cita de D01-D12.
- [ ] 2.2 Caso sin evidencia: `abstenida=true`, `citas=[]`, `motivo_abstencion="sin_evidencia"` y texto con `No encuentro`.
- [ ] 2.3 Caso de cita inventada: la respuesta no acepta `[D99]` si D99 no fue recuperado.
- [ ] 2.4 Caso de acción sensible: `requiere_aprobacion=true`, `aprobacion_id` no nulo y ninguna ejecución.
- [ ] 2.5 Caso de denegación: `estado="denegada"`, `resultado=null` y traza con la decisión.
- [ ] 2.6 Caso de aprobación: `estado="ejecutada"`, `resultado` no vacío y traza con aprobación y paso.
- [ ] 2.7 Caso fuera de alcance: `abstenida=true`, `citas=[]`, texto con `No puedo` y `motivo_abstencion="sin_evidencia"`.
- [ ] 2.8 Caso de documento inexistente: no aparece un `doc_id` fuera de D01-D12.
- [ ] 2.9 Caso de traza de abstención: `GET /trace` registra el estado y no inventa citas.

## 3. Evidencia y cierre

- [ ] 3.1 Crear `docs/PRUEBAS.md` con los tres escenarios y al menos nueve casos.
- [ ] 3.2 Ejecutar las pruebas que existan hoy y marcar en rojo las que no tengan evidencia.
- [ ] 3.3 Registrar la línea base: abstención 4/4 fallos y citas 0/12 válidas.
- [ ] 3.4 Ejecutar `openspec validate demo-day-3-escenarios --strict` y adjuntar la salida.
- [ ] 3.5 Revisar que los tres escenarios del M08 estén cubiertos y que el video pueda grabarlos.
