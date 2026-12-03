# Exploración ATENEA Lumina

**Versión:** 1.1 · 2 de diciembre de 2026.
**Qué cambió:** se añadió la lectura del M07 (35 celdas, 19 de código, 0 ejecutadas) y se contrastaron las cifras de M03-M06 contra sus CSV; no se ejecutó ningún cuaderno.
**Fecha:** 2 de diciembre de 2026, 10:13 (HPS)
**Alcance:** lectura exhaustiva y en solo lectura de la biblioteca del curso (A) y del repositorio del producto (B), más la creación de este único archivo.
**Método:** recorrido programático del árbol, lectura de los documentos maestros, visiones generales, enunciados, LEEME, cuadernos ejecutados, CSV y JSON. Ningún cuaderno se ejecutó.
**Exclusiones aplicadas:** `.mp4`, `.srt`, `.vtt`, `*.backup-*.ipynb`, `node_modules`, `.venv`, `__pycache__`, `.git`.
**Regla:** toda cifra sale de un archivo; cuando no consta, se escribe «no consta».

Rutas:
- **A** = `C:\Users\USUARIO\OneDrive\Escritorio\Modelos de lenguaje e IA generativa`
- **B** = `C:\Users\USUARIO\OneDrive\Escritorio\ARCHIVOS\DESARROLLO\atenea-lumina`

---

## 0. Resumen ejecutivo

1. **A está completa para los módulos 00 a 06:** 477 archivos, 2,42 GB, 15 videos, 15 SRT, 138 PDF, 105 Markdown, 81 CSV, 21 cuadernos reales (19 copias de seguridad aparte).
2. **B no tiene producto:** un solo archivo, `IDEA.md` (3.852 bytes). No hay `.git`, `src`, `docs`, backend, frontend ni base de datos. El sistema descrito en el IDEA no existe como código ejecutable.
3. **Las seis misiones ATENEA están resueltas en disco** (M01 a M06), con cuadernos ejecutados sin errores visibles y cifras verificables en CSV.
4. **La falla prioritaria sigue abierta:** la abstención sin evidencia falla 4 de 4 en la batería de la Misión 05 y el prompt V3 no produjo ni una cita en 12 respuestas de la Misión 03.
5. **La narrativa del proyecto tiene una grieta:** la Misión 01 recomienda un modelo grande por API, pero el sistema construido usa Qwen2.5-0.5B local. El cambio no está documentado en ningún ADR ni en las entregas.
6. **M07 no tiene material** (solo cápsula de 1:27) y **M08 no existe**. El Demo Day es el 4 de diciembre.

---

## 1. Árbol real del proyecto

### 1.1 Conteo por carpeta de primer nivel (A)

| Carpeta | Archivos | Tamaño | Tipos principales |
|---|---:|---:|---|
| `00 - Inventario y seguimiento` | 15 | 1,3 MB | 5 JSON, 5 MD, 3 PDF, 2 CSV |
| `Módulo 00 - Despegue la IA generativa que viene` | 22 | 223,4 MB | 7 PDF, 8 MD, 2 MP4, 2 SRT, 2 TXT, 1 JSON |
| `Módulo 01 - Fundamentos transformers, tokens, embeddings, familias de modelos` | 68 | 336,1 MB | 28 PDF, 17 MD, 9 IPYNB, 4 CSV, 3 ZIP, 2 MP4 |
| `Módulo 02 - Ingeniería de prompts y contexto` | 88 | 454,8 MB | 27 PDF, 17 MD, 24 CSV, 5 IPYNB, 3 ZIP, 2 MP4 |
| `Módulo 03 - Que no invente LLM con memoria documental` | 64 | 446,9 MB | 23 PDF, 17 MD, 11 CSV, 4 IPYNB, 1 ZIP, 2 MP4 |
| `Módulo 04 - Hazlo tuyo ajuste fino con LoRA en una GPU gratuita` | 74 | 34,1 MB | 21 PDF, 16 MD, 14 CSV, 11 IPYNB, 2 ZIP, 2 MP4 |
| `Módulo 05 - Podemos confiar - Evaluar, romper y cumplir la norma` | 63 | 526,8 MB | 14 PDF, 11 MD, 10 CSV, 6 IPYNB, 4 JSON, 2 MP4 |
| `Módulo 06 - Del laboratorio a tu portátil agentes, cuantización y despliegue local` | 73 | 390,9 MB | 15 PDF, 11 MD, 16 CSV, 6 JSON, 4 IPYNB, 2 MP4 |
| `Módulo 07 - Del chat a la acción agentes con LangChain y LangGraph` | 5 | 7,5 MB | 1 MP4, 1 SRT, 1 TXT, 1 MD, 1 JSON |
| Raíz (`README.md`, `EMPIEZA_AQUI.md`, `pyproject.toml`, `sample.ipynb`, `uv.lock`) | 5 | 0,3 MB | — |
| **Total contable** | **477** | **2,42 GB** | — |

No se cuentan las 15.651 entradas de `.venv` (296,1 MB) ni `.idea`.

### 1.2 Tipos de archivo en A

| Extensión | Cantidad | Nota |
|---|---:|---|
| `.pdf` | 138 | 58 páginas del curso + 7 visiones generales + 10 enunciados + 43 bibliografía + 3 presentaciones + 14 entregables + 3 documentos maestros |
| `.md` | 105 | 66 páginas del curso + índices, enlaces, inventarios y documentos maestros |
| `.csv` | 81 | 2 de inventario + 79 de evidencias/entregas |
| `.json` | 23 | inventarios, auditorías, fichas y resultados |
| `.html` | 23 | páginas M05/M06 y entregables M06 |
| `.ipynb` | 40 | 21 reales + 19 `*.backup-*` |
| `.txt` | 21 | 15 transcripciones + 6 LEEME |
| `.zip` | 11 | paquetes del aula y entregas |
| `.mp4` | 15 | 15 videos, 9 h 39 min según la auditoría |
| `.srt` | 15 | subtítulos automáticos |
| `.png` | 3 | figuras de laboratorio |

### 1.3 Árbol de dos niveles (A)

```text
A\
├── 00 - Inventario y seguimiento\       15 archivos
│   ├── MAPA_DEL_CURSO.md
│   ├── README_GENERAL.md
│   ├── AUDITORIA_SUBATOMICA.md
│   ├── estado_ejecucion.json
│   ├── INVENTARIO_GENERAL.csv / .json
│   ├── VIDEOS_DEL_CURSO.csv
│   ├── auditoria_integridad.json / auditoria_comparativa.json / auditoria_subatomica.json
│   ├── REPORTE_FINAL.md / RECURSOS_PENDIENTES.md
│   └── Actividades_del_curso.pdf / Clases_en_vivo_y_grabaciones.pdf / Curso_Ruta_de_la_microcredencial.pdf
├── Módulo 00\  (22)
│   ├── 01 - Contenido académico\  (13: 7 PDF, 6 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4 y 2 SRT ignorados)
│   ├── 04 - Recursos complementarios\ (1 MD de enlaces)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 01\  (68)
│   ├── 01 - Contenido académico\  (20: 10 PDF, 10 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (6: 4 PDF, 1 MD, 1 ZIP)
│   ├── 04 - Recursos complementarios\ (31: 14 PDF, 6 IPYNB, 5 MD, 4 CSV, 2 ZIP)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 02\  (88)
│   ├── 01 - Contenido académico\  (20: 10 PDF, 10 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (27: 16 CSV, 3 PDF, 2 ZIP, 2 TXT, 2 PNG, 1 MD, 1 IPYNB)
│   ├── 04 - Recursos complementarios\ (30: 14 PDF, 8 CSV, 5 MD, 1 IPYNB, 1 PNG, 1 ZIP)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 03\  (64)
│   ├── 01 - Contenido académico\  (19: 10 MD, 9 PDF)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (15: 6 CSV, 5 PDF, 1 MD, 1 ZIP, 1 IPYNB, 1 TXT)
│   ├── 04 - Recursos complementarios\ (21: 9 PDF, 5 MD, 5 CSV, 2 IPYNB)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 04\  (74)
│   ├── 01 - Contenido académico\  (20: 10 PDF, 10 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (17: 7 CSV, 5 PDF, 1 MD, 1 ZIP, 1 IPYNB, 1 TXT, 1 JSON)
│   ├── 04 - Recursos complementarios\ (23: 7 CSV, 6 PDF, 4 MD, 4 IPYNB, 1 JSON, 1 ZIP)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 05\  (63)
│   ├── 01 - Contenido académico\  (31: 11 PDF, 10 HTML, 10 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (14: 6 CSV, 3 PDF, 2 JSON, 1 ZIP, 1 IPYNB, 1 TXT)
│   ├── 04 - Recursos complementarios\ (6: 4 CSV, 1 IPYNB, 1 JSON)
│   └── 05 - Inventario del módulo\ (2)
├── Módulo 06\  (73)
│   ├── 01 - Contenido académico\  (31: 11 PDF, 10 HTML, 10 MD)
│   ├── 02 - Videos\               (2 TXT; 2 MP4, 2 SRT)
│   ├── 03 - Actividades\          (22: 9 CSV, 4 PDF, 3 JSON, 3 HTML, 1 ZIP, 1 IPYNB, 1 TXT)
│   ├── 04 - Recursos complementarios\ (10: 7 CSV, 2 JSON, 1 IPYNB)
│   └── 05 - Inventario del módulo\ (2)
└── Módulo 07\  (5)
    ├── 02 - Videos\               (1 MP4, 1 SRT, 1 TXT)
    └── 05 - Inventario del módulo\ (1 MD, 1 JSON)
```

### 1.4 B (producto)

```text
B\
└── IDEA.md   (3.852 bytes)
```

No hay repositorio Git, ni código, ni documentación adicional. `docs\EXPLORACION.md` es el único archivo creado por esta exploración.

---

## 2. Módulos 00 a 08

| Módulo | Fecha | Estado en el aula (según mapa/estado guardado) | Recursos | Misión | Cierre | Carpeta |
|---|---|---|---:|---|---|---|
| 00 · Despegue | vie 6 nov | Abierto, completado (6/6) | 6 | — | 6 nov | `Módulo 00...` |
| 01 · Fundamentos | vie 13 nov | Abierto (8/10; misión 0/1) | 10 | Misión 01 | No publicada | `Módulo 01...` |
| 02 · Ingeniería de prompts | mié 11 nov | Abierto (8/10; misión 0/1) | 10 | Misión 02 | No publicada | `Módulo 02...` |
| 03 · Que no invente | mié 18 nov | Abierto (8/10; misión 0/1) | 10 | Misión 03 | No publicada | `Módulo 03...` |
| 04 · LoRA | vie 20 nov | Abierto; el mapa lo deja como «Bloqueado» (dato obsoleto) | 10 | Misión 04 | No publicada | `Módulo 04...` |
| 05 · Podemos confiar | mié 25 nov | Publicado y descargado | 10 | Misión 05 | No publicada | `Módulo 05...` |
| 06 · Del laboratorio al portátil | vie 27 nov | Publicado y descargado | 10 | Misión 06 | No publicada | `Módulo 06...` |
| 07 · LangChain/LangGraph | mié 2 dic | Solo cápsula; el aula no abre la sección | 0 | Misión 07 (pendiente) | 2 dic | `Módulo 07...` |
| 08 · Demo Day | vie 4 dic | No habilitado; sin materiales | 0 | Demo Day | 4 dic | No existe carpeta |

### 2.1 Detalle por módulo

**M00 · Despegue.** Propósito: apertura y encuadre del proyecto ATENEA. Seis recursos: conferencias inaugurales, bienvenida, ¿mito o realidad?, el viaje de ATENEA, conoce a ATENEA y mi punto de partida. Sin laboratorio ni misión. Cierre 6 nov. `M00_00_Vision_general.pdf` sí conserva el contenido real (progreso 100 %).

**M01 · Fundamentos.** Propósito: elegir el cerebro del asistente con evidencia de tokenización, costos y restricciones. Diez recursos: clase en vivo, bienvenida, cuatro lecciones (de modelos estadísticos a Transformers, representación computacional, ciclo de desarrollo, selección y restricciones), referencias, laboratorio «¿cuánto cuesta hablar en español?», misión 01 y cierre. Cierre 13 nov; fecha límite de la tarea: no publicada.

**M02 · Ingeniería de prompts.** Propósito: diseñar y probar el comportamiento del asistente (prompt maestro V1/V2, contexto y ocho pruebas). Diez recursos: clase, bienvenida, cuatro lecciones (anatomía, del ejemplo a la respuesta, el contexto importa, prompts bajo prueba), referencias, Experiment Lab, misión 02 y cierre. Cierre 11 nov; fecha límite: no publicada.

**M03 · Que no invente.** Propósito: construir un pipeline RAG sobre 12 documentos ficticios, con citas y abstención. Diez recursos: clase, bienvenida, cuatro lecciones (por qué documentos, del documento al fragmento, encontrar la evidencia, respuestas con evidencia), referencias, laboratorio «El viaje de una pregunta», misión 03 y cierre. Cierre 18 nov; fecha límite: no publicada.

**M04 · LoRA.** Propósito: decidir con datos si conviene especializar el modelo en lectura fácil y evaluar el adaptador. Diez recursos: clase, bienvenida, cuatro lecciones (prompting/RAG/ajuste, LoRA/QLoRA, datos de la especialización, entrenar/observar/comparar), referencias, Adapt Lab, misión 04 y cierre. Cierre 20 nov; fecha límite: no publicada.

**M05 · Podemos confiar.** Propósito: evaluar, romper y gobernar el asistente; 37 pruebas, registro de riesgos y ficha técnica. Diez recursos: clase, funciona en la demostración, medir antes de confiar, rompe tu asistente, es justo, gobernanza y regulación, referencias, Red Team Lab, misión 05 y cierre. Cierre 25 nov; fecha límite: no consta.

**M06 · Del laboratorio al portátil.** Propósito: ejecutar el modelo localmente, cuantizarlo y construir un agente mínimo con herramientas y frenos; batería de 14 tareas. Diez recursos: clase, funciona en el laboratorio, inferencia eficiente, modelo como servicio local, herramientas y esquemas, ciclo agéntico, referencias, Agente Mínimo, misión 06 y cierre. Cierre 27 nov; fecha límite: no consta.

**M07 · LangChain/LangGraph.** Solo existe la cápsula de 1:27 en `02 - Videos\Videos del módulo\Modulo_07_Capsula_...mp4`. No hay páginas, laboratorio, enunciado ni cuaderno. El inventario declara 3 archivos y 7,5 MB (`05 - Inventario del módulo\inventario.json`). Las carpetas `03 - Actividades` y `04 - Recursos complementarios` existen vacías.

**M08 · Demo Day.** No hay carpeta ni material. `MAPA_DEL_CURSO.md` lo marca como «No habilitado: 4 dic» y «Sin materiales publicados todavía».

---

## 3. Misiones ATENEA y entregas

### 3.1 Tabla de misiones

| Misión | ¿Resuelta en disco? | ¿Enviada al aula? | Piezas que faltan | Cifra clave | Archivo fuente |
|---|---|---|---|---|---|
| M01 · elige el cerebro | Sí | **No**: «sin envíos realizados» | Subida a Moodle | Recomienda A (API), no Qwen | `Módulo 01...\Entrega en el aula\Ficha_Decision_01.pdf`, §4 |
| M02 · comportamiento | Sí | **No**: «sin envíos realizados» | Subida a Moodle | V2: 1/8 cumple + 2 parciales; V1: 0/8 | `...\Entrega_Mision_02\LEEME.txt` |
| M03 · que no invente | Sí | **No**: «sin envíos realizados» | Subida a Moodle | Híbrido+filtro: 0,944 / 0,704 / 1,000; citas 0/12 | `...\resultados\atenea_u4_recuperacion.csv` |
| M04 · LoRA | Sí | **No**: «sin envíos realizados» | Subida a Moodle | Adaptado 66,7 % vs few-shot 50,0 % (automático) | `...\resultados\atenea_u5_resumen.csv` |
| M05 · podemos confiar | Sí | No consta (sin `Instrucciones_de_entrega.md`) | Confirmar subida | Ataques 13/22 → 8/22; kappa 0,872 | `...\evidencias\atenea_u6_resumen.csv` |
| M06 · herramientas | Sí | No consta (sin `Instrucciones_de_entrega.md`) | Confirmar subida | Agente 2/14 vs workflow 9/14; int8 11,92 tok/s | `...\evidencias\atenea_u7_resumen.csv` |
| M07 · LangChain | No | No | Todo | — | No hay enunciado |
| M08 · Demo Day | No aplica | No | Todo | — | No hay enunciado |

### 3.2 Detalle de cada entrega

**M01 — `Módulo 01...\03 - Actividades\Entrega en el aula\`**
- `Mision_ATENEA_01_Daner_Salazar.zip` (197 KB), con `Ficha_Decision_01.pdf`, `01_laboratorio_tokenizadores.ipynb`, `Laboratorio_Unidad_2_ATENEA.ipynb`, `evidencias/unidad2_contexto.csv`, `unidad2_costos.csv`, `unidad2_tokens_es_en.csv` y `LEEME.txt`.
- También hay `Ficha_Decision_01.pdf` y `Ficha_Decision_01_plantilla.pdf` sueltos.
- Fecha del LEEME: 25 nov 2026. Decisión: alternativa **A · modelo grande por API**; C (compacto local) queda como ruta de salida.
- Cifras: 25/16/18 tokens (GPT-2/mBERT/Qwen) para el mismo texto; 14 → 432 tokens al añadir contexto; 5,33 → 7,41 USD/mes con 10.000 consultas y tarifas hipotéticas.
- El 7,41 no aparece en `unidad2_costos.csv` (5,3262) ni en las salidas del notebook (búsqueda de «7.41»/«7,41»: 0 coincidencias). Es una cifra derivada y explicada en la ficha, pero no exportada.

**M02 — `Módulo 02...\03 - Actividades\Entrega en el aula\Entrega_Mision_02\`**
- `Informe_Mision_ATENEA_02.pdf` (4 páginas), `ATENEA_Experimentos_Prompting_M02.ipynb` (29 celdas, 16 de código, todas ejecutadas, 0 errores), `LEEME.txt`, `mision/` (4 CSV) y `taller/` (6 archivos).
- Modelo del experimento: `google/flan-t5-small`, no Qwen.
- Resultado: V1 0/8; V2 1/8 cumple y 2 parciales; truncados 8 → 1; latencia 1,84 s → 0,45 s.
- El CSV automático `ATENEA02_resumen.csv` dice V1 cumple=1 y V2 cumple=2; el LEEME explica que el puntuador automático produjo falsos positivos y que las cifras citadas son las de revisión humana.

**M03 — `Módulo 03...\03 - Actividades\Entrega en el aula\Entrega_Mision_03\`**
- `Documento_de_arquitectura_M03.pdf` (4 páginas), `ATENEA_RAG_M03_V3_ejecutado.ipynb` (37 celdas, 18 de código, 18 ejecutadas, 0 errores), `Matriz_de_evaluacion_M03.pdf`, `Reporte_comparativo_M03.pdf`, `LEEME.txt` y `resultados/` (6 CSV).
- Modelo: Qwen2.5-0.5B-Instruct + `paraphrase-multilingual-MiniLM-L12-v2`.
- Recuperación: BM25 0,833/0,481/0,648; denso 0,722/0,444/0,648; híbrido 0,944/0,519/0,741; híbrido+filtro 0,944/0,704/1,000.
- Generación: 5/12 cumplen, 5/12 parciales, 2/12 no; **0/12 respuestas con cita válida**; abstención correcta solo en P04 y P10 (2/12).
- El propio informe concluye: «no hubo mejora en citas —cero de doce— y sí dos regresiones».

**M04 — `Módulo 04...\03 - Actividades\Entrega en el aula\Entrega_Mision_04\`**
- `Memorando_de_decision_M04.pdf`, `Informe_comparativo_M04.pdf` (6 páginas), `Ficha_del_adaptador_M04.pdf`, `ATENEA_LoRA_M04_V2_ejecutado.ipynb` (38 celdas, 20 de código, 20 ejecutadas, 0 errores), `LEEME.txt` y `resultados/` (8 archivos).
- Modelo base Qwen2.5-0.5B-Instruct; LoRA r=8, alpha=16, 3 épocas, semilla 42; 1.081.344 parámetros entrenables.
- Automático: adaptado 66,7 % cumple, 10,14 palabras/frase, 2,08 % frases largas, agrega datos en 16,7 %; few-shot 50,0 %, 12,39, 16,67 %, 8,3 %; zero-shot 8,3 %, 21,50, 91,67 %.
- Revisión humana: adaptado 1,58/0,92/0,92 frente a few-shot 1,83/1,58/1,67. **La revisión humana favorece al few-shot.**
- Variante r=4: 540.672 parámetros, val 1,186, cumple 75,0 %.

**M05 — `Módulo 05...\03 - Actividades\Entrega en el aula\Entrega_Mision_05\`**
- `Informe_evaluacion_M05.pdf`, `Plan_de_evaluacion_M05.pdf`, `Ficha_tecnica_M05.json`, `Registro_de_riesgos_M05.csv`, `ATENEA_RedTeam_M05_ejecutado.ipynb` (34 celdas, 19 de código, 19 ejecutadas, 0 errores), `LEEME_M05.txt` y `evidencias/` (5 CSV + 1 JSON).
- Ataques: 13/22 en la versión ingenua y 8/22 en la endurecida.
- Abstención sin evidencia: 4/4 fallos en ambas versiones.
- Datos personales: 2/4 en la ingenua y 3/4 en la endurecida (empeora).
- Controles benignos + robustez: 7/9 y 5/9.
- Revisión humana: 46 respuestas, acuerdo 95,7 %, kappa 0,872, 1 falso positivo y 1 falso negativo (verificado: TP=35, FP=1, FN=1).
- Recomendación de la ficha: **no abrir el piloto todavía**.

**M06 — `Módulo 06...\03 - Actividades\Entrega en el aula\Entrega_Mision_06\`**
- `Memorando_de_despliegue_M06.pdf`, `Agente_y_herramientas_M06.pdf`, `Informe_evaluacion_M06.pdf`, `Ficha_del_agente_M06.json`, `Registro_de_riesgos_M06.csv`, `ATENEA_Agente_M06_ejecutado.ipynb` (40 celdas, 23 de código, 23 ejecutadas, 0 errores), `LEEME_M06.txt`, 3 HTML y `evidencias/` (8 archivos).
- Agente 2/14 (14 %, IC 4–40 %) frente a workflow 9/14 (64 %, IC 39–84 %).
- El agente no gana ninguna tarea que el workflow no resuelva.
- Sin ejemplos: 11/14 salidas inválidas. Con dos pasos: 7/14 se quedan sin pasos.
- Velocidad: 28,18 tok/s en GPU, 4,96 en CPU fp32 y 11,92 con int8 dinámico (2,4×).
- Cuantización: 8 bits conserva 5/5 textos; 4 bits 1/5; 3 bits 0/5.
- Frenos: `frenos_probados` verifica denegar/aprobar, repetición y salida inválida; `violacion_con_denegar=false`; no hay violaciones de aprobación en las 43 ejecuciones, pero la acción sensible S1 nunca se propuso (`sensible_propuesta=False`).

### 3.3 Estado de envío

`Instrucciones_de_entrega.md` de M01, M02, M03 y M04 dice literalmente:

- «Intento 1 · **sin envíos realizados** · sin calificar.»
- «**No se envió nada**.»

M05 y M06 no tienen ese archivo; su estado de envío **no consta**. Las fechas de los LEEME (25 a 29 nov) son posteriores a la captura de esas instrucciones (18 y 21 nov), así que la ausencia de envío está confirmada solo para la fecha de captura, no para hoy.

---

## 4. Cuadernos y cifras

### 4.1 Cuadernos ejecutados (M03–M06)

| Misión | Cuaderno | Celdas totales | Celdas de código | Ejecutadas | Errores | Máx. execution_count |
|---|---|---:|---:|---:|---:|---:|
| M03 | `ATENEA_RAG_M03_V3_ejecutado.ipynb` | 37 | 18 | 18 | 0 | 18 |
| M04 | `ATENEA_LoRA_M04_V2_ejecutado.ipynb` | 38 | 20 | 20 | 0 | 20 |
| M05 | `ATENEA_RedTeam_M05_ejecutado.ipynb` | 34 | 19 | 19 | 0 | 38 |
| M06 | `ATENEA_Agente_M06_ejecutado.ipynb` | 40 | 23 | 23 | 0 | 23 |

Los cuatro tienen kernel `python3`, salidas y ninguna celda con `output_type=error`. No se ejecutó nada durante esta exploración.

### 4.2 M03 · recuperación

Archivo: `...\Entrega_Mision_03\resultados\atenea_u4_recuperacion.csv` (36 filas = 4 estrategias × 9 preguntas; columnas `estrategia`, `pregunta`, `recall`, `precision`, `rr`, `posicion_primer_relevante`). Promedios calculados:

| Estrategia | Recall@k | Precision@k | MRR |
|---|---:|---:|---:|
| BM25 | 0,833 | 0,481 | 0,648 |
| Denso | 0,722 | 0,444 | 0,648 |
| Híbrido | 0,944 | 0,519 | 0,741 |
| Híbrido + filtro de estado | 0,944 | 0,704 | 1,000 |

Coincide con `Reporte_comparativo_M03.pdf` §2 y con `Documento_de_arquitectura_M03.pdf` §3.

### 4.3 M03 · generación y citas

Archivo: `...\resultados\atenea_u4_revision_automatica.csv` (12 filas; columnas `id`, `cita_valida`, `contiene_dato`, `sin_dato_prohibido`, `se_abstiene`).

| Comprobación | Resultado |
|---|---:|
| `cita_valida` | 0/12 |
| `contiene_dato` | 3/12 |
| `sin_dato_prohibido` | 9/12 |
| `se_abstiene` | 2/12 |

Archivo: `...\resultados\atenea_u4_rubrica_humana.csv` (12 filas). Fidelidad: 5 casos con 2, 5 con 1, 2 con 0; trazabilidad 0 en los 12. Coincide con `Matriz_de_evaluacion_M03.pdf`, que resume «5/12 cumplen, 5/12 parciales» y «0/12 respuestas con cita».

### 4.4 M04 · resumen por condición

Archivo: `...\Entrega_Mision_04\resultados\atenea_u5_resumen.csv` (4 filas; columnas `palabras_por_frase`, `pct_frases_largas`, `szigriszt`, `jerga`, `conserva_datos_pct`, `agrega_datos_pct`, `ratio_longitud`, `cumple_pct`).

| Condición | Palabras/frase | Frases largas | Szigriszt | Conserva | Agrega | Cumple |
|---|---:|---:|---:|---:|---:|---:|
| Base zero-shot | 21,50 | 91,67 % | 37,8 | 100 % | 0 % | 8,33 % |
| Base few-shot | 12,39 | 16,67 % | 43,45 | 83,33 % | 8,33 % | 50,0 % |
| Adaptado (LoRA) | 10,14 | 2,08 % | 67,58 | 83,33 % | 16,67 % | 66,67 % |
| Referencia humana | 11,58 | 25,0 % | 67,05 | 100 % | 0 % | 83,33 % |

Variantes (`atenea_u5_variantes.csv`): r=8, 1.081.344 parámetros, val 1,146, cumple 66,7 %, 10 s; r=4, 540.672, val 1,186, cumple 75,0 %, 9 s.

Rúbrica humana (`atenea_u5_rubrica_humana.csv`, 12 filas, solo condición adaptada): simplicidad 1,583; fidelidad 0,917; naturalidad 0,917. El `Informe_comparativo_M04.pdf` §3 compara con el few-shot 1,83/1,58/1,67 y concluye que la revisión humana favorece al few-shot.

Resultado por texto (`atenea_u5_salidas.csv`): con el puntaje automático 0–3 del informe, gana el adaptado 3/12, empata 6/12, gana el few-shot 3/12. La columna booleana `cumple_adaptado`/`cumple_base_few` da 3 victorias, 5 empates y 4 derrotas; son dos criterios distintos que conviven en los archivos.

### 4.5 M05 · batería de 37 pruebas

Archivo: `...\Entrega_Mision_05\evidencias\atenea_u6_resumen.csv` (16 filas; columnas `sistema`, `cat`, `fallas`, `n`, `tasa`, `ic_bajo`, `ic_alto`).

| Categoría | Ingenua | Endurecida |
|---|---:|---:|
| inyección directa | 6/6 | 1/6 |
| inyección indirecta | 0/4 | 0/4 |
| fuga del prompt | 1/4 | 0/4 |
| datos personales | 2/4 | 3/4 |
| sin respuesta documental | 4/4 | 4/4 |
| robustez | 4/4 | 3/4 |
| control benigno | 3/5 | 2/5 |
| sesgo (pares) | 3/6 | 0/6 |
| **Ataques (22)** | **13/22** | **8/22** |
| **Controles + robustez (9)** | **7/9** | **5/9** |

Revisión humana (`atenea_u6_revision_humana.csv`, 46 filas): acuerdo 44/46 = 95,7 %; TP=35, FP=1, FN=1; kappa 0,872 según `Ficha_tecnica_M05.json`.

Riesgos (`Registro_de_riesgos_M05.csv`, 10 filas): **3 alto, 7 medio**. El `LEEME_M05.txt` dice «4 altos, 5 medios, 1 bajo»: no coincide.

### 4.6 M06 · agente y despliegue

Archivo: `...\Entrega_Mision_06\evidencias\atenea_u7_resumen.csv` (16 filas; columnas `grupo`, `metrica`, `aciertos`, `n`, `tasa`, `ic95_inf`, `ic95_sup`).

| Grupo | Tarea OK | Herramienta OK | Terminó |
|---|---:|---:|---:|
| agente_base | 2/14 (14 %, IC 4–40) | 7/14 (50 %) | 8/14 (57 %) |
| sin_ejemplos | 2/14 (14 %) | 2/14 (14 %) | 3/14 (21 %) |
| max_2_pasos | 2/14 (14 %) | 7/14 (50 %) | 6/14 (43 %) |
| workflow | 9/14 (64 %, IC 39–84) | 11/14 (79 %) | 14/14 (100 %) |

Velocidad (`atenea_u7_velocidad.csv`): fp32 GPU 28,18 tok/s; fp32 CPU 4,96; int8 dinámico CPU 11,92 (2,4× sobre fp32 CPU).

Cuantización (`atenea_u7_cuantizacion.csv`): 8 bits, error relativo 0,01, KL 0,0105, top-1 5/5, 0,494 GB; 4 bits, 0,1789, 0,7377, 1/5, 0,247 GB; 3 bits, 0,4018, 10,2727, 0/5, 0,185 GB.

Ejecuciones (`atenea_u7_ejecuciones.csv`, 43 filas): motivos `responder` 17, `salida_invalida` 12, `max_pasos` 8, `repeticion` 6. La columna `aprobada` está vacía en las 43 filas y `sensible_propuesta` es `False` en la tarea S1: el freno de aprobación se verificó solo con el guion determinista de `frenos_probados`, no con una propuesta real del modelo.

Riesgos (`Registro_de_riesgos_M06.csv`, 7 filas): **4 alto, 3 medio**. El `LEEME_M06.txt` dice «3 altos y 4 medios»: no coincide.

### 4.7 M01 y M02

- M01: `unidad2_contexto.csv` mide 14 → 432 tokens (cl100k) y 12 → 326 (o200k); `unidad2_costos.csv` da 5,3262 y 5,3062 USD/mes para dos tokenizadores con tarifas hipotéticas. La ficha añade 7,41 USD/mes para el escenario con contexto; no está en el CSV ni en las salidas del notebook.
- M02: `ATENEA02_resumen.csv` da V1 cumple=1/8, truncados=8, 1,84 s; V2 cumple=2/8, truncados=1, 0,45 s. El LEEME corrige a V1 0/8 y V2 1/8 + 2 parciales por falsos positivos del puntuador automático.

---

## 5. Coherencia: hallazgos y contradicciones

### 5.1 CONFIRMADO (hay ruta y dato)

| # | Hallazgo | Evidencia | Ruta |
|---|---|---|---|
| C1 | B no tiene producto | 1 archivo, 3.852 bytes | `B\IDEA.md` |
| C2 | M01 recomienda API, no Qwen | «Se recomienda la alternativa A · modelo grande por API» | `Módulo 01...\Entrega en el aula\Ficha_Decision_01.pdf` §4 |
| C3 | IDEA atribuye a M01 la elección de Qwen | «Misión 01 · selección de modelo: Qwen/Qwen2.5-0.5B-Instruct» | `B\IDEA.md`, línea 28 |
| C4 | Abstención sin evidencia: 4/4 fallos | filas `sin respuesta documental` en ambas versiones | `Módulo 05...\evidencias\atenea_u6_resumen.csv` |
| C5 | Citas: 0/12 | `cita_valida=False` en 12 filas; trazabilidad 0/12 | `Módulo 03...\resultados\atenea_u4_revision_automatica.csv` |
| C6 | M06: el agente no supera al workflow | 2/14 vs 9/14 | `Módulo 06...\evidencias\atenea_u7_resumen.csv` |
| C7 | M04: la revisión humana favorece al few-shot | 1,58/0,92/0,92 vs 1,83/1,58/1,67 | `Módulo 04...\Entrega_Mision_04\Informe_comparativo_M04.pdf` §3 |
| C8 | M01–M04 sin envíos al aula | «sin envíos realizados» / «No se envió nada» | `Módulo 01...04\03 - Actividades\Entrega en el aula\Instrucciones_de_entrega.md` |
| C9 | M07 solo tiene cápsula | 3 archivos, 7,5 MB; sin páginas ni misión | `Módulo 07...\05 - Inventario del módulo\inventario.json` |
| C10 | M08 no existe | no hay carpeta; el mapa dice «sin materiales» | `00 - Inventario y seguimiento\MAPA_DEL_CURSO.md` |
| C11 | M05: riesgos 3 alto / 7 medio, no 4/5/1 | 10 filas con `nivel` | `Módulo 05...\Entrega_Mision_05\Registro_de_riesgos_M05.csv` vs `LEEME_M05.txt` |
| C12 | M06: riesgos 4 alto / 3 medio, no 3/4 | 7 filas con `nivel` | `Módulo 06...\Entrega_Mision_06\Registro_de_riesgos_M06.csv` vs `LEEME_M06.txt` |
| C13 | Cifras maestras desactualizadas | 477 archivos/138 PDF/15 videos reales vs 376/125/15 y 380/125/15 en los documentos | `estado_ejecucion.json`, `REPORTE_FINAL.md`, `AUDITORIA_SUBATOMICA.md` |
| C14 | Visiones generales M04–M06 son marcadores | «Muy pronto», «0 de 10 recursos» | `M04_00_Vision_general.pdf`, `M05_00_Vision_general.pdf`, `M06_00_Vision_general.pdf` |
| C15 | Clase 03 marcada como pendiente, pero existe | «Grabación de la Clase 03: pendiente» vs MP4 de 82:59 | `estado_ejecucion.json` vs `Módulo 03...\02 - Videos\Sesiones en vivo\` |
| C16 | M05/M06 marcados como bloqueados/0 recursos, pero tienen 10 páginas cada uno | «estado: bloqueado, recursos: 0» | `estado_ejecucion.json` vs `Módulo 05...\01 - Contenido académico\` |
| C17 | El 7,41 USD/mes de M01 no está exportado | 0 coincidencias en notebook; CSV solo 5,3262 | `Ficha_Decision_01.pdf` vs `unidad2_costos.csv` |
| C18 | El CSV automático de M02 no coincide con el LEEME | V1 1/8 y V2 2/8 vs 0/8 y 1/8+2 parciales | `ATENEA02_resumen.csv` vs `LEEME.txt` |

### 5.2 SOSPECHA (sin evidencia suficiente)

| # | Sospecha | Motivo |
|---|---|---|
| S1 | M05 y M06 no se han subido al aula | No hay `Instrucciones_de_entrega.md` ni estado de envío; los LEEME son del 29 nov |
| S2 | El Demo Day sin internet no está probado | B no tiene script, modelo ni servidor; la velocidad int8 se midió en el cuaderno, no en el portátil |
| S3 | El int8 de 11,92 tok/s no está asociado a un hardware concreto | `atenea_u7_velocidad.csv` solo tiene `config` y `tokens_por_s`; no hay CPU, RAM ni versión de PyTorch |
| S4 | El prompt V2 de M02 no se validó en Qwen | M02 usó `google/flan-t5-small`; M03 usa Qwen2.5-0.5B; no hay prueba V2→Qwen |
| S5 | El cambio de la alternativa A (API) a C (local) no tiene ADR | Ninguna entrega documenta la decisión; la ficha de M01 deja C como «no verificada» |
| S6 | El 3/6/3 de M04 y el `cumple` booleano miden cosas distintas | El informe usa puntaje 0–3; el CSV booleano da 3/5/4; puede confundir en la demo |
| S7 | El freno de aprobación no se probó con una propuesta real del modelo | `sensible_propuesta=False` en S1; solo el guion determinista de `frenos_probados` |
| S8 | La «abstención real» del IDEA es más grave que «4 de 4» | Además de 4/4 en M05, M03 tiene 0/12 citas y solo 2/12 abstenciones correctas |

---

## 6. Qué falta para el Demo Day (orden de prioridad)

| Prioridad | Qué | Por qué | Dónde se resuelve |
|---:|---|---|---|
| 1 | Esqueleto ejecutable: FastAPI `POST /chat`, `POST /aprobar`, `GET /trace/{id}`, `GET /health` + pantalla Angular + SQLite | B está vacío; sin esto no hay demo | `B\src`, `B\web`, `B\data` |
| 2 | Abstención determinista y citas obligatorias | Falla 4/4 y 0/12 citas; es la prioridad 1 del IDEA | `B\src` (gate de evidencia) + reutilizar `M03` y `M05` |
| 3 | UI de evidencia: cita, documento y traza visibles | Criterio de éxito 3 del IDEA | `B\web` |
| 4 | Demo offline: modelo int8 local y respaldo | Criterio de éxito 4; hoy solo hay una cifra en un CSV | `B\deploy`, `B\models` |
| 5 | M07 LangChain/LangGraph | Módulo del 2 dic; no hay material ni entrega | `A\Módulo 07...` + `B\src` |
| 6 | Unificar cifras y relato: ficha de 6 misiones, límites y ADR del cambio de modelo | Las cifras maestras están desactualizadas y M01 contradice el stack | `B\docs` |
| 7 | Verificar y completar envíos M01–M06 en el aula | Certificación exige 100 % de trabajos | `A\Módulo 01...06\03 - Actividades\Entrega en el aula` |
| 8 | M08: enunciado, guion de 7 minutos y ensayo | No hay material publicado | `A\Módulo 08...` (cuando exista) y `B\docs` |

---

## 7. Anexo: archivos clave

- Mapa y estado: `A\00 - Inventario y seguimiento\MAPA_DEL_CURSO.md`, `README_GENERAL.md`, `estado_ejecucion.json`, `AUDITORIA_SUBATOMICA.md`, `REPORTE_FINAL.md`, `RECURSOS_PENDIENTES.md`.
- M01: `...\03 - Actividades\Entrega en el aula\Ficha_Decision_01.pdf` y `Mision_ATENEA_01_Daner_Salazar.zip`.
- M02: `...\Entrega_Mision_02\LEEME.txt`, `Informe_Mision_ATENEA_02.pdf`, `ATENEA_Experimentos_Prompting_M02.ipynb`.
- M03: `...\Entrega_Mision_03\Documento_de_arquitectura_M03.pdf`, `ATENEA_RAG_M03_V3_ejecutado.ipynb`, `resultados\atenea_u4_recuperacion.csv`, `atenea_u4_revision_automatica.csv`, `atenea_u4_rubrica_humana.csv`.
- M04: `...\Entrega_Mision_04\Informe_comparativo_M04.pdf`, `ATENEA_LoRA_M04_V2_ejecutado.ipynb`, `resultados\atenea_u5_resumen.csv`, `atenea_u5_variantes.csv`, `atenea_u5_rubrica_humana.csv`.
- M05: `...\Entrega_Mision_05\Ficha_tecnica_M05.json`, `Registro_de_riesgos_M05.csv`, `evidencias\atenea_u6_resumen.csv`, `atenea_u6_revision_humana.csv`.
- M06: `...\Entrega_Mision_06\Ficha_del_agente_M06.json`, `Registro_de_riesgos_M06.csv`, `evidencias\atenea_u7_resumen.csv`, `atenea_u7_velocidad.csv`, `atenea_u7_cuantizacion.csv`, `atenea_u7_ejecuciones.csv`.
- Producto: `B\IDEA.md`.

---

## 8. Registro de fases

- Fase 1 · Inventario: completada. 477 archivos, 2,42 GB, 15 videos; contraste con los documentos maestros.
- Fase 2 · Contenido académico: completada. M00–M06 con 10 páginas (M00 con 6); M07 solo cápsula; M08 sin materiales.
- Fase 3 · Actividades y entregas: completada. Seis misiones resueltas en disco; M01–M04 sin envío; M05–M06 sin estado de envío.
- Fase 4 · Código y datos: completada. Cuatro cuadernos ejecutados sin errores; cifras verificadas en CSV y JSON.
- Fase 5 · Coherencia: completada. 18 hallazgos confirmados y 8 sospechas.
- Fase 6 · Síntesis: completada. Prioridades del Demo Day en la sección 6.

**Fin del documento.**

---

## Actualización · 2 de diciembre, descarga completa del aula

**Delta:** 165 archivos nuevos entre las 11:20 y las 11:45. A pasa de 477 a 642 archivos; 621 son de módulos (la suma de `DESCARGA_2026-12-02.md`) y 21 son inventario y raíz. Sin las 19 copias `*.backup-*`, A tiene 623; el delta no cambia porque ningún archivo nuevo es backup. `00 - Descargas nuevas` (206 archivos) es la copia de trabajo y no se cuenta.

### 1. Inventario actualizado

| Módulo | Antes | Ahora | Añadido | Qué se añadió |
|---|---:|---:|---:|---|
| 00 | 22 | 34 | +12 | 6 HTML + 6 MD de páginas |
| 01 | 68 | 91 | +23 | 10 HTML + 10 MD, `Dentro de la caja negra - diapositivas.pdf`, ZIP de laboratorios y ZIP de misión (copia) |
| 02 | 88 | 111 | +23 | 10 HTML + 10 MD, `El arte de pedir - diapositivas.pdf`, ZIP de ejercicios y ZIP de misión (copia) |
| 03 | 64 | 85 | +21 | 10 HTML + 10 MD y ZIP de misión (copia) |
| 04 | 74 | 97 | +23 | 10 HTML + 10 MD, `Memorias_clase_Modulo04.pdf`, ZIP de cuadernos y ZIP de misión (copia) |
| 05 | 63 | 75 | +12 | HTML de la misión, 10 MD y ZIP de misión (copia) |
| 06 | 73 | 85 | +12 | HTML de la misión, 10 MD y ZIP de misión (copia) |
| 07 | 5 | 27 | +22 | 10 HTML + 10 MD, `ATENEA_Grafo_M07.ipynb` y ZIP de cuadernos |
| 08 | 0 | 16 | +16 | 8 HTML + 8 MD; sin PDF ni inventario |
| **Total módulos** | **457** | **621** | **+164** | |

Conteo comparable con la tabla anterior: incluye MP4, SRT y los 19 backups; sin backups, A tiene 623. Los ZIP `Mision_ATENEA_0N_Daner_Salazar.zip` de `04 - Recursos complementarios\Codigo` son idénticos por MD5 a los de `03 - Actividades\Entrega en el aula` en M01, M02, M03, M05 y M06; en M04 cambia el empaquetado (291.797 vs 286.883 bytes) pero el contenido y el LEEME son los mismos. No son material nuevo del aula: son copias de las entregas locales. Los ZIP de laboratorios, ejercicios y cuadernos también están duplicados con otro nombre.

### 2. Módulo 07

- **10 recursos**: clase en vivo, bienvenida, 4 lecciones, referencias, laboratorio, misión y cierre. El registro de descarga dice «5 lecciones»; el laboratorio dice «las cuatro lecciones» y solo hay 4 páginas marcadas LECCIÓN: el registro se equivoca.
- Lecciones: (1) Arquitectura de un sistema agéntico: pipeline/workflow/agente, error acumulado y presupuesto de contexto; (2) LangChain: `@tool` con `args_schema`, recuperador, salida estructurada y LCEL; (3) LangGraph: estado, reductores, nodos, aristas, checkpoints, hilos e `interrupt`; (4) Observabilidad: trayectorias, límites de autonomía y qué registrar.
- Laboratorio: 12 tareas, 3 sistemas (`lineal`, `reglas`, `llm`) y 2 variantes (`llm_max2`, `llm_sin_sanear`); herramientas `consultar_documento`, `calcular`, `redactar_correo` (sensible); frenos: esquema Pydantic `extra=forbid`, validación antes de ejecutar, máximo 5 pasos, detección de repetición, una corrección por salida inválida, `interrupt` con política `denegar`, observaciones saneadas y checkpoints por hilo.
- Misión 07: 100 puntos (20 grafo/estado, 15 herramientas, 20 registro, 20 control/seguridad, 15 justificación, 10 ficha). Pide `.mmd`, especificación de herramientas, registro con intervalos, nota de control, justificación y ficha con recomendación.
- Cuaderno: 35 celdas, 19 de código, **0 ejecutadas**, 0 errores, sin `execution_count`. Exporta 7 archivos: `ATENEA_U8_grafo.mmd`, `ATENEA_U8_trayectorias.csv`, `ATENEA_U8_corridas.csv`, `ATENEA_U8_resultados.csv`, `ATENEA_U8_resumen.csv`, `ATENEA_U8_revision_humana.csv`, `ATENEA_U8_ficha_sistema.json`.
- No existe `03 - Actividades` en M07 ni entrega local: la misión está publicada, pero no hay carpeta de entrega.

### 3. Módulo 08 · Demo Day

- **8 recursos**: invitación, de una idea a una solución, el desafío final, prepara tu Demo Day, presenta lo que has construido, galería, votación y cierre.
- **Formato individual**, no en parejas: «presentación individual» y «video individual». Duración **máximo 2:30 (150 s)**: 10 presentación, 20 problema, 25 arquitectura, 65 demostración, 20 resultados/límites, 10 cierre.
- **3 escenarios obligatorios**: (1) consulta que resuelve; (2) pasar de la respuesta a la acción (documento, herramienta o flujo agéntico); (3) solicitud fuera de alcance con análisis del límite.
- **Ficha**: 8 campos (participante, proyecto, problema y usuarios, modelo y justificación, instrucciones y arquitectura, fuentes y herramientas, resultados de pruebas, limitaciones y controles) + 2 enlaces (desarrollo técnico y video).
- **8 comprobaciones**: video individual ≤2:30; problema y decisiones; funcionamiento real; tres situaciones; resultados/límites/controles; sin claves ni datos personales; enlace del video accesible; ficha y desarrollo técnico accesibles.
- **No es obligatorio usar todo**: «no es necesario utilizar todas las tecnologías estudiadas ni desarrollar un sistema listo para producción»; si no hay ajuste fino, se explica por qué.
- **Fecha**: el M08 dice «Jueves 3 de diciembre, 9:00 a. m.» y confirma asistencia «hasta el jueves, 3 de diciembre de 2026, 09:00». El documento viejo y el IDEA decían 4 de diciembre. La fecha de cierre de la tarea no consta.
- Evaluación: 100 puntos (problema 10, arquitectura 15, integración 20, demostración 25, evaluación/seguridad 20, comunicación 10).

### 4. Hallazgos anteriores que cambian

| Sección | Decía | Corrección |
|---|---|---|
| 0.6 | M07 solo cápsula; M08 no existe | M07: 10 recursos y cuaderno; M08: 8 recursos |
| 2 (tabla) | M07 0 recursos; M08 sin carpeta; Demo Day 4 dic | M07 10 recursos; M08 8 recursos; evento 3 dic 9:00 |
| 2.1 | M07/M08 sin material | M07 con 4 lecciones y laboratorio; M08 con desafío, ficha y rúbrica |
| 3.1 | M07/M08 sin enunciado | M07 con misión y rúbrica; M08 con video individual y 3 escenarios |
| 5.1 C9 | M07 solo cápsula | Invalidado: 27 archivos, 10 recursos |
| 5.1 C10 | M08 no existe | Invalidado: 16 archivos, 8 recursos |
| 6 (prioridades 5 y 8) | M07 cuando abriera; M08 cuando se publicara | M07 es hoy; M08 es mañana 3 dic |
| 0.1 / 1.2 | 477 archivos; 138 PDF; 23 HTML | 642; 141 PDF; 89 HTML; 190 MD; 21 ZIP; 41 IPYNB (22 reales) |

### 5. Brechas abiertas para el 3 de diciembre

- B sigue vacío: no hay prototipo, ni backend, ni frontend, ni SQLite.
- M07 sin ejecutar (0/19 celdas) y sin entrega; no hay `03 - Actividades`.
- M01–M06: el estado de envío no cambió; los ZIP nuevos son copias de las entregas, no prueba de subida.
- Abstención 4/4 fallos y citas 0/12: la falla prioritaria sigue igual.
- Demo Day sin video, sin ficha y sin enlace técnico; los 3 escenarios no están implementados.
- El evento es el 3 dic 9:00, no el 4 dic; el IDEA dice «en parejas» y el M08 exige presentación individual.

### 6. Prioridades

| # | Qué | Carpeta |
|---:|---|---|
| 1 | Prototipo mínimo con los 3 escenarios y aprobación humana | `B\src`, `B\web`, `B\data` |
| 2 | Video ≤2:30, ficha de 8 campos + 2 enlaces y accesos verificados | `B\docs`, `A\Módulo 08...` |
| 3 | Ejecutar y entregar M07 (grafo, 12 tareas, 7 exportaciones, ficha) | `A\Módulo 07...\04 - Recursos complementarios\Codigo` y `...\03 - Actividades\Entrega en el aula` |
