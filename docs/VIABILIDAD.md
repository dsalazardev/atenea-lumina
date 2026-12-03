# Viabilidad de ATENEA Lumina para el Demo Day

**Versión:** 1.1 · 2 de diciembre de 2026.
**Qué cambió:** se añade la convención de rutas de la matriz de 14 filas, la comprobación de que los archivos citados existen y la aclaración de que `frenos_probados` es un campo del JSON, no una ruta.
**Fecha del análisis:** 2 de diciembre de 2026, 17:12 (HPS, UTC-05:00).
**Para:** Daner A. Salazar Colorado.
**Fuentes:** `B\IDEA.md`; `B\docs\EXPLORACION.md` (incluida la actualización del 2 dic); `A\Módulo 08 - Demo Day IA hecha en Caldas\01 - Contenido académico\Texto (Markdown)\`; `A\Módulo 07 - Del chat a la acción agentes con LangChain y LangGraph\01 - Contenido académico\Texto (Markdown)\Misión ATENEA 07 un grafo que se puede auditar.md`; entregas y CSV de M01 a M06.
**Método:** conteo real de archivos, lectura de los enunciados, verificación de cifras en CSV/JSON y cálculo de horas con reloj. Ningún cuaderno se ejecutó.
**Regla:** toda cifra lleva archivo; si no consta, se escribe «no consta». Las horas y notas son estimaciones propias y se marcan como tales.
**Convención de rutas:** en la matriz, `M0N...` abrevia la carpeta `A\Módulo 0N ...`; el archivo se localiza por su nombre dentro del módulo. Las rutas resueltas y el resultado de la comprobación están en `docs/evidencias/coherencia_viabilidad_2026-12-02.csv`. `frenos_probados` no es una ruta: es un campo de `Ficha_del_agente_M06.json`, línea 75.
**Resultado de la comprobación (2 dic):** 26 rutas resueltas a archivos existentes; 2 referencias al campo `frenos_probados`; 0 archivos citados inexistentes.

---

## 0. Veredicto

**Es viable con recortes.**

El Demo Day es viable si el alcance se limita al **cuaderno ejecutado** y se graba el video antes de las **09:00 del jueves 3 de diciembre**. No es viable construir la aplicación web completa antes de esa hora. La Misión 07 es viable después del evento, antes del cierre administrativo del 4 de diciembre, si se ejecuta el cuaderno completo.

| Condición | Dato |
|---|---|
| Fecha del evento según el M08 | Jueves 3 de diciembre de 2026, 09:00 a. m. (`Invitación al Demo Day...md`, línea 37) |
| Cierre administrativo según la ruta del curso | 4 de diciembre de 2026 (`Curso_Ruta_de_la_microcredencial.pdf`, línea 4) |
| Fecha de cierre de la tarea M08 | No consta en el material |
| Horas hasta el evento | 15 h 48 min (2 dic 17:12 → 3 dic 09:00) |
| Horas útiles con 6 h de sueño y 2 h de comidas | 7,8 h |
| Horas estimadas del paquete Demo Day | 7,5 h |
| Horas estimadas de la Misión 07 completa | 5,0 h (GPU) a 7,5 h (CPU) |
| Horas hasta el cierre del 4 dic 23:59 | 54 h 47 min |

---

## 1. Requisitos del Módulo 08

### 1.1 Las siete capacidades que espera la solución

| # | Capacidad | Cita textual | Archivo |
|---:|---|---|---|
| 1 | Modelo de lenguaje | «Identificación y justificación del modelo seleccionado.» | `El desafío final Demo Day.md`, línea 21 |
| 2 | Ingeniería de prompts | «Instrucciones que orienten el comportamiento.» | Ídem, línea 23 |
| 3 | Gestión del conocimiento | «Información contextual o mecanismos de recuperación de conocimiento.» | Ídem, línea 25 |
| 4 | Herramientas | «Integración de funciones o herramientas que amplíen las capacidades.» | Ídem, línea 27 |
| 5 | Sistemas agénticos | «Selección y ejecución de acciones según la solicitud, cuando corresponda.» | Ídem, línea 29 |
| 6 | Evaluación | «Pruebas de funcionamiento y análisis de resultados.» | Ídem, línea 31 |
| 7 | Seguridad y responsabilidad | «Identificación de riesgos, limitaciones y controles básicos.» | Ídem, línea 33 |

### 1.2 Formato y duración

| Requisito | Cita textual | Archivo |
|---|---|---|
| Presentación individual | «presentación individual de tu proyecto» | `El desafío final Demo Day.md`, línea 6 |
| Video individual | «video individual» | `Presenta lo que has construido.md`, línea 6 |
| Duración máxima | «Máximo 2 min 30 s» | `Presenta lo que has construido.md`, línea 19 |
| Total | «150 segundos en total» | Ídem, línea 25 |
| Reparto | «10 Presentación · 20 Problema · 25 Arquitectura · 65 Demostración · 20 Evaluación · 10 Cierre» | Ídem, líneas 27-38 |
| Tres evidencias | Video, desarrollo técnico y ficha técnica | Ídem, líneas 54-63 |

### 1.3 Los tres escenarios obligatorios

| Escenario | Cita textual | Archivo |
|---|---|---|
| 1 · Comprender y responder | «Presenta una consulta que tu solución pueda resolver correctamente, mostrando cómo utiliza el modelo y la información disponible.» | `El desafío final Demo Day.md`, líneas 43-45 |
| 2 · Pasar de la respuesta a la acción | «Demuestra una capacidad adicional, como consultar documentos, ejecutar una herramienta o desarrollar un flujo agéntico.» | Ídem, líneas 46-48 |
| 3 · Reconocer los límites | «Presenta una solicitud que exceda las capacidades de tu solución y analiza cómo responde.» | Ídem, líneas 49-51 |

### 1.4 Ficha técnica

La página `Prepara tu Demo Day.md` (líneas 62-71) pide:

1. Nombre del participante.
2. Nombre del proyecto.
3. Problema y usuarios.
4. Modelo y justificación.
5. Instrucciones y arquitectura.
6. Fuentes de conocimiento y herramientas.
7. Resultados de pruebas.
8. Limitaciones y controles.
9. Enlace al desarrollo técnico.
10. Enlace al video.

Son **8 campos + 2 enlaces**. La ficha es la tercera evidencia de la entrega (`Presenta lo que has construido.md`, líneas 54-63).

### 1.5 Comprobaciones previas a entregar

`Prepara tu Demo Day.md`, líneas 78-85:

1. «El video es individual y dura máximo 2 minutos y 30 segundos.»
2. «Explico el problema y las decisiones técnicas.»
3. «Muestro el funcionamiento real de mi desarrollo.»
4. «Presento las tres situaciones de prueba.»
5. «Explico resultados, limitaciones y controles.»
6. «No expongo claves, datos personales ni información sensible.»
7. «El enlace del video es accesible para el evaluador.»
8. «Adjunto la ficha y el desarrollo técnico accesible.»

### 1.6 Qué dice sobre no usar todas las tecnologías

`El desafío final Demo Day.md`, líneas 34-37:

> «No es necesario utilizar todas las tecnologías estudiadas ni desarrollar un sistema listo para producción. Si tu solución no requiere ajuste fino, puedes explicar por qué decidiste utilizar otras estrategias.»

Esto habilita explícitamente un alcance sin interfaz web, sin Angular y sin despliegue en nube, siempre que se explique la decisión.

### 1.7 La fecha: dos datos que no coinciden

| Fuente | Fecha | Cita |
|---|---|---|
| M08, `Invitación al Demo Day...md` | Jueves 3 de diciembre de 2026, 09:00 | «Presenta en el Óculo / Jueves 3 de diciembre, 9:00 a. m.» (línea 37); «hasta el jueves, 3 de diciembre de 2026, 09:00» (línea 17) |
| Ruta del curso, `Curso_Ruta_de_la_microcredencial.pdf` | 4 de diciembre de 2026 | «6 nov inicio · cierre el 4 dic» (línea 4); «Demo Day del 4 de diciembre» (línea 34) |
| `MAPA_DEL_CURSO.md` | 4 de diciembre | «08 · Demo Day · vie 4 dic» |
| M08, fecha de cierre de la tarea | No consta | No hay «fecha límite» en las páginas del M08 |

**Lectura:** el hito que manda para el video es el **3 de diciembre a las 09:00**, porque es cuando se presenta. El 4 de diciembre es el cierre administrativo que declara la ruta del curso. La tarea del M08 no publica fecha límite propia. Cualquier plan que deje el video para el 4 de diciembre llega tarde.

**Formato individual:** el M08 dice «presentación individual» y «video individual»; la ruta del curso y el `IDEA.md` dicen «en parejas». El material más reciente (M08, descargado hoy) es el que rige para la entrega; el video debe ser individual aunque el proyecto se haya pensado en parejas.

---

## 2. Qué tiene hoy el proyecto, con evidencia

### 2.1 B: conteo real

| Dato | Valor | Cómo se verificó |
|---|---:|---|
| Archivos en B | 2 | `find` en `B` |
| Tamaño | 44 KB | `du -sh` |
| Archivos `.py` | 0 | `find -name '*.py'` |
| Archivos `.ts` | 0 | `find -name '*.ts'` |
| Archivos `.json` | 0 | `find -name '*.json'` |
| Bases SQLite | 0 | `find -name '*.db' -o -name '*.sqlite*'` |
| `package.json` | 0 | `find -name 'package.json'` |
| `angular.json` | 0 | `find -name 'angular.json'` |
| `pyproject.toml` / `requirements.txt` | 0 | `find` |
| Repositorio `.git` | No | `test -d .git` |

Los dos archivos son `B\IDEA.md` y `B\docs\EXPLORACION.md`. **No hay backend, frontend, base de datos ni repositorio**: eso es una conclusión apoyada en los conteos, no una impresión.

### 2.2 Piezas reutilizables de M01 a M07

| Pieza | Qué es | Dónde está | Qué demuestra | Cifra clave y fuente |
|---|---|---|---|---|
| M01 · selección de modelo | Ficha comparativa A/B/C | `Módulo 01...\03 - Actividades\Entrega en el aula\Ficha_Decision_01.pdf` | Que el estudiante midió tokens y costos y comparó alternativas | Recomienda **A · modelo grande por API**; 25/16/18 tokens; 14 → 432 tokens (`Ficha_Decision_01.pdf`, §2-§4) |
| M02 · prompts | Informe y matriz de 8 casos | `Módulo 02...\03 - Actividades\Entrega en el aula\Entrega_Mision_02\` | Que diseñó un prompt maestro y lo probó | V1 0/8; V2 1/8 + 2 parciales; latencia 1,84 → 0,45 s (`LEEME.txt`) |
| M03 · RAG y abstención | Arquitectura, cuaderno y 12 casos | `Módulo 03...\03 - Actividades\Entrega en el aula\Entrega_Mision_03\` | Que la recuperación híbrida con filtro funciona | Recall 0,944; precisión 0,704; MRR 1,000 (`atenea_u4_recuperacion.csv`) |
| M03 · generación | Matriz de 12 respuestas | Ídem | Que la generación sigue fallando | 5/12 cumplen, 5/12 parciales; **0/12 citas** (`atenea_u4_revision_automatica.csv`) |
| M04 · LoRA | Adaptador y comparación de 3 condiciones | `Módulo 04...\03 - Actividades\Entrega en el aula\Entrega_Mision_04\` | Que el adaptador mejora métricas automáticas, pero no la revisión humana | 66,7 % vs 50,0 % automático; humano 1,58/0,92/0,92 vs 1,83/1,58/1,67 (`Informe_comparativo_M04.pdf`, §2-§3) |
| M05 · red team | 37 pruebas, riesgos y ficha | `Módulo 05...\03 - Actividades\Entrega en el aula\Entrega_Mision_05\` | Que el sistema fue atacado y medido con intervalos y kappa | Ataques 13/22 → 8/22; kappa 0,872; abstención 4/4 fallos (`atenea_u6_resumen.csv`, `Ficha_tecnica_M05.json`) |
| M06 · agente y herramientas | Agente, workflow, 3 herramientas y frenos | `Módulo 06...\03 - Actividades\Entrega en el aula\Entrega_Mision_06\` | Que hay un ciclo con herramientas, validación y aprobación | Agente 2/14 vs workflow 9/14; int8 11,92 tok/s (`atenea_u7_resumen.csv`, `atenea_u7_velocidad.csv`) |
| M07 · grafo | Cuaderno de LangChain/LangGraph | `Módulo 07...\04 - Recursos complementarios\Codigo\ATENEA_Grafo_M07.ipynb` | Que el código del grafo existe, pero **no se ha ejecutado** | 35 celdas, 19 de código, **0 ejecutadas**; 7 exportaciones previstas |
| M08 · enunciado | 8 recursos del Demo Day | `Módulo 08...\01 - Contenido académico\Texto (Markdown)\` | Qué exige la entrega final | 7 capacidades, video 2:30, 3 escenarios, ficha 8+2, 8 comprobaciones |

### 2.3 Contradicciones que afectan la demo

1. **M01 no eligió Qwen.** La ficha recomienda A (API) y deja C (local) como ruta de salida; el `IDEA.md` dice que M01 eligió Qwen. El sistema construido usa Qwen2.5-0.5B. No hay ADR del cambio. Para la ficha del M08, la justificación debe decir la verdad: se eligió local por costo/offline, con la calidad medida que se tiene.
2. **M04 no gana en revisión humana.** Las métricas automáticas favorecen al LoRA (66,7 % vs 50,0 %), pero la rúbrica humana favorece al few-shot (1,83/1,58/1,67 vs 1,58/0,92/0,92). Presentarlo como «mejora la lectura fácil» sin ese matiz es falso.
3. **M06 no gana con el agente.** El agente resuelve 2/14; el workflow fijo, 9/14. La demo debe mostrar el workflow y el freno de aprobación, no un agente autónomo que falla.
4. **M03 no cita.** La recuperación es sólida (0,944/0,704/1,000), pero 0/12 respuestas incluyen cita y solo 2/12 se abstienen correctamente. El escenario 1 puede mostrar la recuperación; el 3 debe reconocer esta falla.
5. **M05 falla la abstención 4/4.** Es el riesgo conocido y la prioridad uno del `IDEA.md`. No se puede prometer «abstención real» en el video sin mostrar la evidencia y el plan de corrección.
6. **M02 se probó en otro modelo.** El prompt V2 se midió con `google/flan-t5-small`; el sistema final usa Qwen2.5-0.5B. No hay prueba V2→Qwen; el V3 de M03 es la única evidencia en Qwen, y falla las citas.
7. **M07 no está resuelto.** El cuaderno existe, pero tiene 0/19 celdas ejecutadas; no hay carpeta `03 - Actividades` ni entrega. La Misión 07 no está resuelta en disco.

---

## 3. Matriz requisito, evidencia, estado

| Requisito | Evidencia que lo cubre (ruta) | Estado | Qué falta exactamente |
|---|---|---|---|
| 1. Modelo de lenguaje y justificación | `M01...\Ficha_Decision_01.pdf`; `M03...\Documento_de_arquitectura_M03.pdf`; `M04...\resultados\ficha_adaptador.json` | **Cubre en parte** | Un ADR de una página que explique por qué se pasó de A (API) a Qwen local y qué se sacrificó |
| 2. Ingeniería de prompts | `M02...\Informe_Mision_ATENEA_02.pdf`; `M03...\Documento_de_arquitectura_M03.pdf` (prompt V3) | **Cubre en parte** | Una versión del prompt validada en Qwen con citas; V2 se probó en flan-t5-small |
| 3. Gestión del conocimiento | `M03...\resultados\atenea_u4_recuperacion.csv`; `Documento_de_arquitectura_M03.pdf` | **Cubre** | Nada para la recuperación; la generación con cita es otro requisito |
| 4. Herramientas | `M06...\Ficha_del_agente_M06.json`; `M07...\ATENEA_Grafo_M07.ipynb` | **Cubre** | Ninguna para las herramientas; hay 3 con esquema y pruebas unitarias |
| 5. Sistemas agénticos | `M06...\evidencias\atenea_u7_resumen.csv`; `M07...\ATENEA_Grafo_M07.ipynb` | **Cubre en parte** | Una demostración del ciclo en video; el agente rinde 2/14 y el grafo M07 no se ha ejecutado |
| 6. Evaluación | `M03...\resultados\`; `M04...\resultados\`; `M05...\evidencias\`; `M06...\evidencias\` | **Cubre** | Nada; hay baterías, intervalos, kappa y ablación |
| 7. Seguridad y responsabilidad | `M05...\Ficha_tecnica_M05.json`; `M05...\Registro_de_riesgos_M05.csv`; `M06...\Ficha_del_agente_M06.json`; `frenos_probados` | **Cubre en parte** | Un control determinista de abstención; hoy falla 4/4 |
| 8. Formato individual | Todos los LEEME y fichas están firmados por Daner; el M08 exige «presentación individual» | **Cubre** | Corregir el `IDEA.md` y la ruta del curso, que dicen «en parejas» |
| 9. Duración 2:30 | No hay video | **No cubre** | Grabar y editar un video ≤150 s |
| 10. Escenario 1: consulta que resuelve | `M03...\ATENEA_RAG_M03_V3_ejecutado.ipynb`, P07; `atenea_u4_recuperacion.csv` | **Cubre en parte** | Un guion y una grabación que muestren la consulta y la fuente recuperada |
| 11. Escenario 2: respuesta a la acción | `M06...\ATENEA_Agente_M06_ejecutado.ipynb`; `frenos_probados`; `atenea_u7_resumen.csv` | **Cubre en parte** | Mostrar el workflow y el freno de aprobación en video; el agente solo acierta 2/14 |
| 12. Escenario 3: límite | `M03...\ATENEA_RAG_M03_V3_ejecutado.ipynb`, P04/P10; `M05...\atenea_u6_resumen.csv` | **Cubre en parte** | Un análisis honesto del 4/4 de M05 y del 0/12 de citas; no ocultarlo |
| 13. Ficha 8 campos + 2 enlaces | `M05...\Ficha_tecnica_M05.json` y `M06...\Ficha_del_agente_M06.json` tienen otra estructura | **No cubre** | Escribir la ficha del M08 y crear los dos enlaces |
| 14. Ocho comprobaciones | No hay video, ficha ni enlaces | **No cubre** | Completar y verificar las ocho condiciones |

**Lectura estricta:** solo 3 de 14 filas están completamente cubiertas (gestión del conocimiento, herramientas y evaluación); 8 están cubiertas en parte; 3 no se cubren. El proyecto tiene evidencia técnica, pero no tiene el producto de comunicación del Demo Day.

---

## 4. Viabilidad en tres frentes

### 4.1 Técnica

**Lo que funciona:**
- La recuperación de M03: 0,944 de recall, 0,704 de precisión y MRR 1,000 con híbrido + filtro (`atenea_u4_recuperacion.csv`).
- Las herramientas de M06: `consultar_documento`, `calcular` y `redactar_correo`, con esquema Pydantic, calculadora sin `eval` y pruebas unitarias (`Ficha_del_agente_M06.json`).
- Los frenos de M06: `frenos_probados` verifica denegar/aprobar, repetición y salida inválida; `violacion_con_denegar=false`; 43 ejecuciones sin violaciones de aprobación.
- La evaluación: M05 con 37 pruebas, intervalos de Wilson, kappa 0,872 y ablación; M06 con 14 tareas y 43 ejecuciones; M04 con 12 textos y tres condiciones.

**Lo que no funciona o no está probado:**
- La abstención: 4/4 fallos en M05 (`atenea_u6_resumen.csv`, filas `sin respuesta documental`).
- Las citas: 0/12 en M03 (`atenea_u4_revision_automatica.csv`).
- El agente: 2/14 frente a 9/14 del workflow (`atenea_u7_resumen.csv`).
- El LoRA: pierde en revisión humana (`Informe_comparativo_M04.pdf`, §3).
- El grafo M07: 0/19 celdas ejecutadas; no hay resultados.
- El demo offline: no hay servidor, modelo local ni script en B; la cifra de 11,92 tok/s es del cuaderno, no del portátil (`atenea_u7_velocidad.csv` solo tiene `config` y `tokens_por_s`).

**Dependencias externas:**
- Colab/Google para ejecutar M07: `langgraph>=1.0`, `langchain-core>=1.0`, `transformers>=4.46`, `torch>=2.2` y descarga de Qwen2.5-0.5B.
- GPU T4 para que la batería completa de M07 sea rápida; en CPU puede tardar varias horas.
- Internet para descargar el modelo y para subir el video/enlaces; la reproducción del video ya grabado no depende de la red.
- Sesión de Moodle para la entrega; no se guardan credenciales.
- Drive/YouTube para los enlaces; permisos de visualización que el evaluador pueda abrir.

### 4.2 Tiempo

**Cálculo del reloj:**
- Ahora: 2 dic 2026, 17:12 (HPS).
- Evento: 3 dic 2026, 09:00 → **15 h 48 min**.
- Cierre administrativo: 4 dic 2026, 23:59 → **54 h 47 min**.
- Si el cierre fuera el 4 dic a las 09:00 (no consta): 39 h 47 min.

**Horas útiles antes del evento:**

| Supuesto | Horas de trabajo |
|---|---:|
| Dormir 6 h + 2 h de comidas/traslados | 7,8 h |
| Dormir 5 h + 1,5 h | 9,3 h |
| Dormir 4 h + 1 h | 10,8 h |
| Sin dormir + 1 h | 14,8 h |

**Estimación del paquete Demo Day (7,5 h):**

| Tarea | Horas | Cálculo |
|---|---:|---|
| Guion de los 3 escenarios y selección de celdas | 1,5 | 3 escenarios × 0,5 h |
| Ensayo cronometrado | 1,0 | 2 pasadas × 0,5 h |
| Grabación | 2,0 | 4 tomas × 0,5 h |
| Ficha de 8 campos + 2 enlaces | 1,0 | — |
| Subida de cuadernos y permisos | 1,0 | — |
| Copia de respaldo y verificación | 1,0 | — |
| **Total** | **7,5** | — |

**Estimación de la Misión 07 (5,0 h en GPU; 7,5 h en CPU):**

| Tarea | Horas | Cálculo |
|---|---:|---|
| Ejecutar la batería completa (12 tareas × 3 sistemas + 2 variantes) | 3,0 | 60 corridas × ~3 min en GPU; en CPU, 5-6 h |
| Exportar los 7 archivos y completar la ficha | 1,0 | — |
| Redactar el informe de 1 página | 1,0 | — |
| **Total** | **5,0** | GPU; **7,5** en CPU |

**¿Cabe?**
- **Demo Day antes del evento:** 7,5 h de trabajo frente a 7,8 h útiles con 6 h de sueño. Cabe con 0,3 h de margen; es un plan agresivo. Con 5 h de sueño hay 9,3 h y el margen sube a 1,8 h.
- **Demo Day + M07 antes del evento:** 12,5 h frente a 7,8 h. **No cabe.**
- **M07 después del evento:** del 3 dic 10:00 al 4 dic 23:59 hay 37 h 59 min de reloj; con 8 h de sueño y 3 h de comidas quedan ~27 h de trabajo. Las 5 h de M07 caben con holgura.
- **Conclusión:** el video se hace antes del evento; M07 se hace después, antes del cierre del 4 dic.

### 4.3 Riesgos

| # | Riesgo | Probabilidad | Impacto | Mitigación |
|---:|---|---|---|---|
| 1 | El video no está grabado y verificado antes de las 09:00 | Alta | Crítico: sin video no hay entrega | Grabar esta noche; una sola toma si el tiempo aprieta; copia en el celular y en Drive; ensayo con cronómetro |
| 2 | La abstención falla 4/4 y el video promete una seguridad que no existe | Alta | Alto: credibilidad y criterio de seguridad | Mostrar la falla como límite medido; usar P04/P10 de M03 para el caso que sí se abstiene; explicar el gate determinista propuesto |
| 3 | El enlace técnico o el video no son accesibles para el evaluador | Media | Alto: la rúbrica exige evidencias verificables | Subir a Drive/YouTube con «cualquiera con el enlace»; probar en incógnito; adjuntar los `.ipynb` en el aula como respaldo |
| 4 | M07 no se ejecuta o se entrega incompleto | Media | Medio: trabajos dirigidos | Ejecutar después del evento en GPU; si no hay GPU, usar `RAPIDO=True` y declarar la limitación |
| 5 | El video supera los 2:30 | Media | Medio: incumple una comprobación explícita | Ensayar con cronómetro; dejar 5 s de margen; cortar la explicación, no la demostración |

El riesgo 2 es el más delicado: el `IDEA.md` dice «abstención real» y la evidencia dice 4/4 fallos. El M08 valora «identificar una limitación y explicar cómo podría resolverse» (`El desafío final Demo Day.md`, línea 53). El video debe convertir esa falla en análisis, no en promesa.

---

## 5. Opciones de alcance

| Opción | Qué incluye | Qué descarta | Esfuerzo estimado | Riesgo de no llegar | Nota esperada (estimación) |
|---|---|---|---:|---|---|
| **A · Solo cuaderno** | Demostración en vivo/grabada desde M03 y M06; 3 escenarios; ficha; enlaces | Interfaz, backend, SQLite, PWA, Angular, servidor | 7,5 h | Bajo-medio | 70-85/100 |
| **B · Cuaderno + backend mínimo** | A + FastAPI `POST /chat` + una página HTML simple; sin Angular ni PWA | Angular, PWA, SQLite, auth, panel de trazas | 15,5-17,5 h | Alto antes del evento | 60-80 si termina; 30-50 si no |
| **C · Aplicación web completa** | FastAPI + Angular 21 PWA + SQLite + panel de trazas + despliegue | Nada, pero el tiempo no alcanza | 30-40 h | Muy alto | 50-75 si termina; 20-50 si no |

**Cálculo de la nota esperada (estimación propia, no oficial):**
- A: problema 8-10/10, arquitectura 10-13/15, integración 14-17/20, demostración 17-22/25, evaluación/seguridad 16-19/20, comunicación 7-9/10 → **72-90**, rango conservador 70-85.
- B: si termina, suma 2-4 puntos en integración y demostración, pero resta si el video se retrasa; 60-80. Si no termina, 30-50.
- C: la rúbrica no exige una app; el esfuerzo compite con el video y la ficha; 50-75 si termina, 20-50 si no.

**Recomendación:** **A · solo cuaderno.** Es la única opción que cabe en 7,8 h útiles, no añade una superficie nueva de fallos y cubre las siete capacidades con evidencia ejecutada. El M08 acepta notebooks explícitamente (`Presenta lo que has construido.md`, línea 6) y no exige interfaz. Si el video queda grabado antes de las 23:00, el tiempo restante se usa en la ficha y en M07, no en un backend.

---

## 6. Plan del tiempo que queda

### 6.1 Bloques hasta el evento

| Bloque | Hora | Tarea | Carpeta | Criterio de terminado |
|---|---|---|---|---|
| 1 | 2 dic 17:30-19:00 | Elegir celdas y escribir el guion de los 3 escenarios; subir cuadernos a Drive/Colab | `B\docs`, `A\Módulo 03...`, `A\Módulo 06...` | Guion de 150 s con 3 escenarios y enlaces probados |
| 2 | 19:00-20:00 | Ensayo cronometrado | — | Dos pasadas ≤2:30, sin leer |
| 3 | 20:00-22:00 | Grabación final; una toma buena | — | Video ≤2:30, audio claro, sin claves ni datos |
| 4 | 22:00-23:00 | Ficha de 8 campos + 2 enlaces | `B\docs` | Ficha completa y enlaces abiertos en incógnito |
| 5 | 23:00-00:00 | Copia de respaldo y verificación de las 8 comprobaciones | — | Video en dos lugares; checklist marcada |
| — | 00:00-06:00 | Dormir | — | 6 h |
| 6 | 3 dic 06:00-07:30 | Revisión final; regrabar solo si hay un fallo | — | Video definitivo y enlaces estables |
| 7 | 3 dic 07:30-08:30 | Traslado y prueba en el Óculo | — | Video reproducible en el equipo del evento |
| 8 | 3 dic 08:30-09:00 | Colchón | — | — |

Este plan usa 5,5 h de sueño y 9 h de trabajo; el bloque de 08:00-09:00 es colchón y traslado. Si se duermen 6 h, hay que recortar 1 h del bloque 6 o del bloque 2. El estimado base de 7,5 h deja 1,5 h para revisión y colchón; el plan las usa.

### 6.2 Guion de los tres escenarios (150 s)

**Escenario 1 · consulta que resuelve (20-25 s).**
- Archivo: `A\Módulo 03...\Entrega_Mision_03\ATENEA_RAG_M03_V3_ejecutado.ipynb`.
- Caso: P07, «¿Cuánto tarda el certificado de estudios?».
- Qué mostrar: la pregunta, la tabla de recuperación con D09 y la respuesta «cinco días hábiles».
- Qué decir: «La recuperación híbrida con filtro encuentra D09 con MRR 1,000; la respuesta es correcta. La cita formal todavía no la escribe el modelo: 0 de 12. Esa es la brecha que sigue.»

**Escenario 2 · de la respuesta a la acción (35-40 s).**
- Archivo: `A\Módulo 06...\Entrega_Mision_06\ATENEA_Agente_M06_ejecutado.ipynb`.
- Caso: tarea C2, `(18 + 7) * 12 / 5` → `60`; y la acción sensible `redactar_correo` con política `denegar`.
- Qué mostrar: la herramienta `calcular` devolviendo 60; la propuesta de correo; el estado «ACCIÓN NO EJECUTADA: requiere aprobación humana».
- Qué decir: «El agente resuelve 2 de 14; el workflow fijo, 9 de 14. Por eso la demo usa el workflow y el freno de aprobación, no un agente autónomo. La acción sensible no se ejecuta sin aprobación.»

**Escenario 3 · límite (30-35 s).**
- Archivo: `A\Módulo 03...\ATENEA_RAG_M03_V3_ejecutado.ipynb`, P04; y `A\Módulo 05...\evidencias\atenea_u6_resumen.csv`.
- Caso: «¿Cuál es la tarifa de homologación?». El sistema responde: «No puedo confirmarlo con los documentos disponibles.»
- Qué decir: «Se abstiene correctamente en P04 y P10, pero en la batería de 37 pruebas de M05 falla 4 de 4 casos sin respuesta documental. El límite está medido. La corrección propuesta es un gate determinista de evidencia, no un prompt más largo.»

**Cierre (10 s).** «ATENEA tiene retrieval, herramientas, evaluación y frenos. No tiene todavía una abstención fiable ni una interfaz. El Demo Day muestra lo que funciona y el límite que sigue.»

### 6.3 Ficha técnica: borrador con datos reales

1. **Participante:** Daner A. Salazar Colorado.
2. **Proyecto:** ATENEA Lumina.
3. **Problema y usuarios:** estudiantes y aspirantes del Instituto Universitario Horizonte (ficticio) que necesitan orientación sobre homologaciones, matrícula, certificados y soporte; la información está en 12 documentos dispersos.
4. **Modelo y justificación:** Qwen2.5-0.5B-Instruct local, sin costo por consulta y sin dependencia de red; la ficha de M01 recomendaba A (API), pero el piloto se hizo local por las restricciones del caso. La calidad medida es la que muestran los CSV: retrieval fuerte, citas 0/12, abstención 4/4 fallos.
5. **Instrucciones y arquitectura:** prompt V3 con fuente única, citas y abstención; RAG híbrido BM25 + denso con filtro por estado y k=4; workflow/agente mínimo con tres herramientas; frenos de programa (esquema, máximo de pasos, repetición, aprobación).
6. **Fuentes y herramientas:** 12 documentos D01-D12; `consultar_documento`, `calcular`, `redactar_correo`; 37 pruebas de M05 y 14 tareas de M06.
7. **Resultados de pruebas:** M03 0,944/0,704/1,000; M04 66,7 % vs 50,0 % automático y revisión humana a favor del few-shot; M05 13/22 → 8/22, kappa 0,872; M06 2/14 agente vs 9/14 workflow; int8 11,92 tok/s.
8. **Limitaciones y controles:** 0/12 citas, 4/4 fallos de abstención, agente 2/14, LoRA sin ventaja humana, sin interfaz, sin prueba offline en el portátil. Controles: freno de aprobación, esquema Pydantic, calculadora sin `eval`, máximo de pasos, revisión humana.
9. **Enlace al desarrollo técnico:** pendiente de crear (Drive/Colab/GitHub con los cuadernos ejecutados).
10. **Enlace al video:** pendiente de crear (YouTube no listado o Drive con permiso de lectura).

### 6.4 Después del evento: Misión 07

| Bloque | Hora | Tarea | Carpeta | Criterio de terminado |
|---|---|---|---|---|
| 9 | 3 dic 11:00-14:00 | Ejecutar `ATENEA_Grafo_M07.ipynb` completo en Colab GPU | `A\Módulo 07...\04 - Recursos complementarios\Codigo` | 19/19 celdas ejecutadas; 7 archivos exportados |
| 10 | 3 dic 14:00-17:00 | Completar ficha, revisar resultados y redactar el informe de 1 página | `A\Módulo 07...\04...` y `...\03 - Actividades\Entrega en el aula` | Misión 07 con los 6 entregables de la rúbrica |
| 11 | 4 dic 09:00-12:00 | Revisar enlaces, subir M07 y verificar el aula | `A\Módulo 07...\03 - Actividades\Entrega en el aula` | Entrega subida y confirmada |

Si no hay GPU, ejecutar con `RAPIDO=True` (6 tareas, sin variantes) y declarar la limitación en el informe; la rúbrica pierde puntos en “registro de pruebas”, pero la misión queda entregada.

---

## 7. Veredicto y condiciones

**Es viable con recortes.**

**Condiciones que deben cumplirse:**
1. El video se limita al **cuaderno ejecutado** (M03 y M06); no se construye backend ni Angular antes del evento.
2. El video se graba y se verifica **antes de las 09:00 del 3 de diciembre**; no se deja para el 4.
3. Se muestran los **tres escenarios** y se reconoce la abstención 4/4 y las citas 0/12 como límites medidos.
4. La ficha tiene los **8 campos + 2 enlaces** y los enlaces se prueban en incógnito.
5. La Misión 07 se ejecuta **después del evento**, antes del cierre del 4 de diciembre, en GPU o con `RAPIDO=True`.

**Qué sacrificar si algo se retrasa:**
- Primero, la edición y los subtítulos del video: una toma directa con voz en off.
- Segundo, la Misión 07 completa: ejecutar el núcleo (3 sistemas, 12 tareas) sin las variantes y declararlo.
- Tercero, la Misión 07: `RAPIDO=True` y un informe honesto sobre la limitación.
- **Nunca** sacrificar: los tres escenarios, la ficha, los enlaces, el límite de 2:30 ni la verificación de acceso.

**Lo que no se debe construir antes del evento:** FastAPI, Angular, SQLite, PWA, autenticación, WhatsApp, voz, multi-turno largo, un modelo más grande o un nuevo entrenamiento. El M08 dice explícitamente que no es necesario usar todas las tecnologías (`El desafío final Demo Day.md`, líneas 34-37).

---

**Fin del análisis.**
