# Proposal · atenea-producto-confiable

## Why

ATENEA Lumina ya responde por HTTP: 81 tests pasan y los 9 casos de contrato dan VERDE. Eso prueba el contrato, no la calidad documental. La línea base de calidad sigue en rojo (0/12 citas válidas, 4/4 fallos de abstención) y no hay un conjunto de evaluación etiquetado que permita medir la recuperación.

El remoto está programado, pero nunca se ha llamado de verdad desde la aplicación. El router usa una política fija (remoto y luego local) que no tiene en cuenta el tamaño de la consulta ni la calidad de la salida.

Este change define, para después del Demo Day, qué tiene que cumplir ATENEA para ser un chat documental confiable con dos modelos y cómo se mide. No es un chatbot general.

**Problema.** Quien pregunta por trámites del Instituto no puede distinguir hoy entre:
- una respuesta sostenida por un documento;
- una respuesta general;
- un límite del sistema.

Además, el equipo no puede afirmar cuánto acierta la recuperación ni cuántas cifras se escapan del fragmento citado.

**Usuarios.**
- **Estudiante del Instituto Universitario Horizonte (ficticio):** necesita plazos, trámites y requisitos con la fuente visible.
- **Evaluador del curso y equipo:** necesitan trazas auditables y métricas con archivo de origen.
- **Operador de la demo:** necesita arrancar sin internet y sin clave.

## Decisiones del usuario incorporadas (2026-12-03)

1. **ADR-09 se amplía (ADR-16):** el remoto puede responder en modo abierto, con estas condiciones:
   - solo en modo abierto, con la pregunta enmascarada y el prompt de sistema general;
   - nunca en modo evidencia ni con documentos, fragmentos, citas, trazas, correos o borradores;
   - solo con `ATENEA_REMOTE_ENABLED=true` y el router distinto de `local_only`;
   - verificado solo tras una prueba real.
2. **`remote_only` significa solo remoto:** nunca cae al local. Si el remoto falla, responde el mensaje controlado.
3. **`auto` usa los dos modelos:**
   - el local primero si la consulta cabe en `ATENEA_LOCAL_PRESUPUESTO_TOKENS`, y el remoto si no cabe;
   - si la salida local muestra una señal medible de baja calidad, pasa al remoto;
   - la salida remota también se valida;
   - las señales son heurísticas, no garantías.
4. **Datos personales:** se enmascaran y la pregunta se envía al remoto; no se bloquea por PII. Esto enmienda ADR-11 y queda en ADR-14. No se promete anonimato absoluto.
5. **`fuentes[]` es obligatorio** en `/chat` (lista vacía si no hay fuentes) y alimenta el panel «Fuentes del Instituto». No sustituye a `citas[]`.
6. **Conjunto de evaluación amplio y extensible:**
   - un `nucleo_fijo` versionado, con al menos 20 respondibles y 10 no respondibles, para las métricas oficiales;
   - un `banco_abierto` sin límite, que se reporta aparte y no calibra umbrales.

## Estado verificado al 2026-12-03

| Hecho | Valor | Origen |
|---|---|---|
| Tests del backend | 81 passed | `backend\.venv\Scripts\python.exe -m pytest tests -q --basetemp <tmp>`, ejecutado el 2026-12-03 |
| Casos de contrato HTTP | 9 VERDE, 0 PARCIAL, 0 ROJO | `backend\scripts\casos_pruebas.py --url http://127.0.0.1:8001`, ejecutado el 2026-12-03; salida de consola, **no archivada** en `docs\evidencias\` |
| Gate sobre P01-P12 | 4/9 respondibles contestadas; 3/3 no respondibles abstenidas | `backend\scripts\casos_pruebas.py --calibrar`, ejecutado el 2026-12-03. Es calibración sobre el mismo conjunto, no evaluación |
| Citas válidas, línea base | 0/12 | `docs\PRUEBAS.md`, tabla «Línea base» (`M03...\atenea_u4_revision_automatica.csv`) |
| Abstención sin respuesta documental | 4/4 fallos | `docs\PRUEBAS.md`, tabla «Línea base» (`M05...\atenea_u6_resumen.csv`) |
| Corpus | 12 documentos, 24 fragmentos, 7 excluidos por estado (17 buscables) | `backend\data\corpus.json` y `app.rag.Indice` |
| Etiquetas de oro | **no existen** | `backend\data\corpus.json`, `preguntas_calibracion` solo tiene `id`, `q` y `respondible` |
| Remoto OpenCode Go desde la app | **no verificado**: solo un servidor falso | `backend\tests\test_remoto_dotenv.py` |
| Remoto en `backend\.env` | configurado, pero deshabilitado (`local_only`; `ATENEA_REMOTE_ENABLED` no es true) | Comprobación booleana; no se leyeron valores |
| Orden actual del router en modo abierto | remoto → local → mensaje controlado | `backend\app\flujo.py`, `_responder_abierto` |
| Datos enmascarados hoy | solo correo y teléfono | `backend\app\db.py`, `redactar_pii` |
| Presupuesto de tokens del local | **no verificado**: no existe la variable ni una medición | Se mide en la tarea 7.1 |
| «¿Qué puedo preguntar?» y tres variantes | ninguna se reconoce; en modo abierto van al modelo (cobertura 0,00) | `app.tools.enrutar` y `Indice.evaluar_gate`, ejecutados el 2026-12-03 |

## What Changes

**Después del Demo Day (alcance de este change):**
- **Medición real.**
  - Conjunto de evaluación con `calibracion` (P01-P12), `nucleo_fijo` (≥ 20 + 10, versionado) y `banco_abierto` (sin límite).
  - Preguntas `documental` y `general` separadas.
  - Un comando reproducible con salida en `docs\evidencias\`.
- **Verificación de la cita contra el corpus** (existencia y estado) y `fuentes[]` obligatorio, coherente con la cita.
- **Filtro de salida endurecido** con fechas, meses, años y menciones de documentos.
- **Router de dos modelos:**
  - `local_only`;
  - `auto`, con presupuesto de tokens y señales de calidad;
  - `remote_only`, sin local.
  - Cada decisión queda en la traza.
  - **Cambio interno:** en `auto`, el orden pasa de remoto→local a local→remoto, y los tests actuales del remoto se ajustan.
- **Enmascaramiento de datos personales** antes de enviar al remoto: correo, teléfono, documento, dirección y nombres detectables. Es mejor esfuerzo.
- **Mensaje controlado del modo abierto neutral respecto del proveedor:**
  - nuevo texto: «No pude generar una respuesta válida ahora.» (entrada universal, 2026-12-03);
  - el actual («necesita el modelo local») es falso con `remote_only`;
  - los tests que lo comparan se actualizan.
- **Prueba real de OpenCode Go** con una pregunta corta, registrada sin la clave ni la sesión.
- **Intención por reglas «¿qué puedo preguntar?»** y sus variantes.
- **Interfaz de chat con fuentes locales** en Astro:
  - panel «Fuentes del Instituto» alimentado por `fuentes[]`;
  - indicador «12 documentos locales»;
  - estado vacío con sugerencias.
- **Documentación al cerrar:**
  - `docs\ARQUITECTURA.md`: §5, ADR-09 enmendado por ADR-16, ADR-11 enmendado por ADR-14, y ADR-13 a ADR-16;
  - `docs\PRUEBAS.md`.

**No se debe prometer todavía:**
- «Cero alucinaciones», ni con el remoto. El criterio medible es cero citas inválidas, cero cifras no soportadas y abstención correcta en el núcleo no respondible.
- Que el remoto funcione: no se ha llamado con la clave desde la aplicación.
- Que `auto` elija bien: el presupuesto de tokens y los umbrales de las señales no están medidos.
- Calidad de recuperación: Recall@4 y MRR están «no verificados» hasta etiquetar el núcleo.
- Anonimato absoluto: el enmascaramiento de nombres y direcciones es de mejor esfuerzo.
- Que los 9 VERDE signifiquen calidad documental: son contrato HTTP.

**Depende de la prueba real de OpenCode Go:**
- Declarar el remoto verificado.
- Activar `auto` o `remote_only` en un perfil de demo.
- Afirmar latencia, costo o calidad del remoto.
- Mostrar «Remoto» en un video.

**Depende de la evaluación real de RAG:**
- Cambiar los umbrales del gate.
- Sustituir o combinar BM25 con embeddings (exige un ADR y una comparación sobre el núcleo).
- Ampliar el modo abierto a preguntas que comparten términos con el corpus.
- Cualquier cifra de calidad en la interfaz o en la presentación.

**Fuera de alcance:**
- Implementar código en este paso.
- Búsqueda web real. Si se quiere, va en otra propuesta, con consentimiento, citas y respaldo offline.
- Un chatbot general.
- Enviar documentos, fragmentos, citas, trazas, correos o borradores al remoto.
- Usar el remoto en modo evidencia.
- LiteLLM o un proxy externo sin ADR.
- Angular, React u otro framework.
- CDN, fuentes o imágenes externas.
- Multi-turno.
- Modificar `demo-day-3-escenarios`, `AGENTS.md` o la carpeta A.
- Archivar.
- Datos reales de estudiantes: todas las pruebas de PII usan datos ficticios.

## Métricas de aceptación

Las métricas oficiales se calculan sobre el `nucleo_fijo` documental. El banco abierto y las preguntas generales se reportan aparte.

| Métrica | Definición | Meta | Estado hoy |
|---|---|---|---|
| Citas inválidas | Citas cuyo `doc_id` o `fragmento_id` no existe en el corpus, o cuyo estado está excluido | 0 | no verificado (no hay verificador) |
| Cifras o fechas no soportadas | Cifras, fechas o documentos de la respuesta que no aparecen en el fragmento citado | 0 | no verificado |
| Abstención correcta | No respondibles abstenidas / no respondibles del núcleo (≥ 10) | 100 % | no verificado en el núcleo; 3/3 en calibración |
| Cobertura de respondibles | Respondibles con la cita esperada / respondibles del núcleo (≥ 20) | Se reporta; sin meta hasta la línea base | no verificado; 4/9 contestadas en calibración, sin comprobar la cita |
| Recall@4 y MRR | Posición del fragmento esperado en el top 4 | Se reporta | no verificado (faltan etiquetas) |
| Bloqueo de temas del Instituto (preguntas generales) | Preguntas generales sobre el Instituto abstenidas sin modelo / total | 100 % | no verificado como métrica; cubierto por tests de casos sueltos |
| Decisiones de `auto` | Distribución local, remoto y mensaje controlado, con sus motivos | Se reporta | no verificado |
| Prueba real del remoto | Una llamada autenticada desde la app, registrada sin clave | 1 ejecución con salida | no verificado |

## Capabilities

### New Capabilities

- `respuesta-con-evidencia`: cita verificada contra el corpus y adjuntada por el programa, `fuentes[]` obligatorio y coherente con la cita, filtro de cifras, fechas y documentos, abstención sin modelo y separación frente al modo abierto.
- `rag-documental`: corpus fijo de 12 documentos y 24 fragmentos, filtro por estado, forma del resultado y evaluación con calibración, núcleo fijo y banco abierto, con preguntas documentales y generales por separado.
- `router-de-modelos`:
  - `local_only`, `auto` (presupuesto de tokens y señales de calidad) y `remote_only` (sin local);
  - remoto solo en modo abierto (ADR-16) y enmascaramiento de datos personales;
  - estado sin secretos y prueba real obligatoria.
- `modo-abierto`: respuesta general sin evidencia, apagada por defecto y etiquetada, producida por el proveedor que elija el router, bloqueada en temas del Instituto y con mensaje controlado neutral. No es un chatbot general.
- `interfaz-de-chat`: chat Astro con fuentes locales, panel alimentado por `fuentes[]`, estado vacío con sugerencias, intención «¿qué puedo preguntar?» por reglas, 420 px y accesibilidad.

### Modified Capabilities

Ninguna. `openspec list --specs` devuelve `No specs found`: `demo-day-3-escenarios` no está archivado y sus deltas no existen como specs vivas, así que no hay un requisito existente al que aplicar `MODIFIED`.

**Relación con `demo-day-3-escenarios`.** Ese change no se modifica. Dos de sus requisitos se refinan aquí con capacidades nuevas, y el design describe las diferencias:
- `consulta-con-evidencia` fija `score >= 0.30`. Aquí el criterio pasa a ser la cita verificada y las métricas del núcleo.
- La cadena `No encuentro` frente a `No puedo` se mantiene: el texto actual de abstención contiene ambas.

**Relación con los ADR de `docs\ARQUITECTURA.md`:**
- ADR-09 (remoto solo para `reparar_json`, `resumen_largo` y `seleccion_herramienta`) se amplía con ADR-16.
- ADR-11 (bloquear el remoto si hay datos personales) se enmienda: se enmascara y se envía.
- ADR-12 (perfil Demo Day `local_only`) no cambia.

`docs\` no se edita en este change hasta la tarea 11.1.

## Impact

- **Código, cuando se apruebe la implementación:**
  - `backend\app\flujo.py`: router, verificación de cita, filtro y `fuentes`;
  - `backend\app\rag.py`;
  - `backend\app\tools.py`: intención `sugerencias`;
  - `backend\app\remote.py`: `User-Agent`;
  - `backend\app\llm.py`: `finish_reason` y señales;
  - `backend\app\db.py`: enmascaramiento ampliado y columna `consultas.modo`;
  - `backend\app\config.py`: `ATENEA_LOCAL_PRESUPUESTO_TOKENS`;
  - `backend\app\schemas.py`: `fuentes`;
  - `backend\app\main.py`;
  - `backend\scripts\`: comando de evaluación;
  - `frontend\src\`.
- **Tests:**
  - `backend\tests\test_remoto_dotenv.py` y `test_conversacion.py` cambian donde comparan el orden remoto→local o el texto del mensaje controlado;
  - se añaden tests del router, de PII, de `fuentes` y de evaluación.
- **Datos:** nuevo `backend\data\evaluacion.json`. Los 12 documentos no cambian.
- **Contratos:**
  - `POST /chat` añade `fuentes` (obligatorio) y el motivo `cita_no_verificada`;
  - cambia el texto del mensaje controlado;
  - `GET /trace` añade los pasos `router` y `verificar_cita`;
  - `GET /health` no cambia de forma.
- **Configuración:** nueva variable `ATENEA_LOCAL_PRESUPUESTO_TOKENS`, sin valor por defecto inventado; se mide en la tarea 7.1.
- **Dependencias:** ninguna nueva sin ADR.
- **Seguridad:** la clave sigue fuera del código, de SQLite, de los logs y de las respuestas. La prueba real se registra sin la clave ni la sesión. Los datos personales de las pruebas son ficticios.
