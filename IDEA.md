# ATENEA Lumina · IDEA

**Versión:** 2.0 · 2 de diciembre de 2026.
**Qué cambió:** se alinea con el M08 y con `ARQUITECTURA.md` v1.2: presentación individual, HTML sin Angular, Qwen local por defecto y OpenCode Go opcional. Sustituye la versión que hablaba de parejas, Angular PWA y cierre el 4 de diciembre como si fuera el Demo Day.
**Precedencia:** si hay conflicto, manda `docs\VIABILIDAD.md` para el alcance, `docs\ARQUITECTURA.md` para lo técnico y `docs\UML.md` para los diagramas.

## Problema
El Instituto Universitario Horizonte tiene doce documentos ficticios sobre homologaciones, matrículas, certificados y soporte. Están en lenguaje administrativo y repartidos; el estudiante no encuentra la respuesta y termina llamando o desistiendo.

## Qué hace el sistema
1. Responde con el fragmento del documento y una cita verificable; no responde de memoria.
2. Se abstiene cuando ningún documento sostiene la respuesta.
3. Reescribe en lectura fácil con el adaptador LoRA Lumina, fuera del camino crítico.
4. Usa tres herramientas: consultar documentos, calcular y redactar un borrador de correo.
5. No ejecuta acciones sensibles sin aprobación humana; la política por defecto es denegar.
6. Deja una traza por consulta: recuperación, proveedor, modelo, pasos, citas, aprobación y latencia.

## Modalidad y fechas
- **Individual.** El M08 exige presentación y video individuales; no se usa la modalidad en parejas de la versión anterior.
- **Demo Day:** 3 de diciembre de 2026 a las 09:00; el video debe estar grabado antes.
- **Cierre administrativo:** 4 de diciembre de 2026, 23:59; es la entrega en el aula, no el evento.
- **Video:** máximo 2:30, con segmentos 10/20/25/65/20/10 s. **Ficha:** 10 campos y 8 comprobaciones.

## Qué ya existe
- M01-M02: Qwen/Qwen2.5-0.5B-Instruct, ficha de decisión, prompt maestro y matriz de pruebas.
- M03: RAG BM25 + denso con doce documentos, prompt V3 y umbral de abstención.
- M04: adaptador LoRA de lectura fácil, r=8, alpha=16, semilla 42.
- M05-M06: red team, registro de riesgos, agente, herramientas, frenos y batería de 14 tareas.
- M07-M08: LangGraph como evidencia de comparación; Demo Day, tres escenarios y rúbrica de 100 puntos.
- Rutas y cifras: `docs\EXPLORACION.md`, `docs\VIABILIDAD.md` y los CSV de cada misión.

## Arquitectura del Demo Day
- **Backend mínimo:** FastAPI + Uvicorn, con `POST /chat`, `POST /aprobar`, `GET /trace/{id}` y `GET /health`.
- **Interfaz:** HTML + JavaScript servido por FastAPI. **Angular queda descartado** por tiempo; no se necesita build ni PWA.
- **Modelo local:** Qwen2.5-0.5B-Instruct Q8_0 con llama.cpp en CPU; si el GGUF no está listo, el adaptador PyTorch int8 usa el modelo ya medido en M06.
- **Modelo remoto opcional:** DeepSeek V4.1 Flash 1017 en OpenCode Go, con `deepseek-v4.1-flash`, `x-opencode-session` y `opencode.allowance`. El usuario paga Go y puede usarlo en desarrollo; la demo corre en `local_only`.
- **Recuperación:** BM25 + MiniLM + filtro por estado; `k=4` y umbral `score >= 0.30`.
- **Trazas:** SQLite con WAL; sin texto crudo, sin datos personales y sin claves.
- **Despliegue:** el portátil; la iGPU AMD de 2 GB no se usa porque no tiene soporte verificado en ROCm 10.2.

## Los tres escenarios del M08
1. **Comprender y responder:** consulta con evidencia, respuesta corta y cita de D01-D12.
2. **Pasar de la respuesta a la acción:** herramienta propuesta, aprobación humana y ejecución solo si se aprueba.
3. **Reconocer los límites:** solicitud fuera del corpus, respuesta «no puedo» con motivo y cero citas inventadas.

La abstención es la prioridad uno: M05 la reporta en 4/4 fallos y M03 en 0/12 citas válidas. El diseño añade gate determinista y verificador de afirmaciones; no se afirma que esté resuelto hasta medirlo.

## Criterios de éxito
- El sistema responde con cita y documento visible en la interfaz.
- Sin evidencia, se abstiene y no inventa una cita.
- Con `denegar` no se ejecuta la acción sensible; con `aprobar`, sí queda en la traza.
- El Demo Day se repite sin internet y sin clave.
- El video y la ficha se completan con lo que existe, no con promesas.

## Fuera de alcance
Angular PWA, autenticación real, WhatsApp, voz, multi-turno largo, datos reales, LoRA en runtime, modelos de 1.5B o 3B en la demo, streaming, caché distribuida, balanceo y despliegue en nube.

## Regla de trabajo

Ninguna cifra se cita de memoria: sale del CSV de la misión correspondiente. Ningún entregable se redacta antes de que el cuaderno esté ejecutado. Si un dato no está verificado, se escribe «no verificado» y no se usa para decidir.
