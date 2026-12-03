# Spec Delta

## Purpose

Define la recuperación documental de ATENEA sobre su corpus fijo y su evaluación con un conjunto amplio y extensible:
- un núcleo fijo versionado para las métricas oficiales;
- un banco abierto que crece y se reporta aparte;
- sin web ni cambios de método sin comparación medida.

## ADDED Requirements

### Requirement: Corpus fijo y local
La recuperación SHALL operar solo sobre los 12 documentos D01-D12 de `backend\data\corpus.json`, fragmentados en 24 fragmentos por sección. El sistema SHALL NOT consultar la web ni ninguna fuente externa para recuperar evidencia, y SHALL NOT añadir documentos que no estén en ese archivo.

#### Scenario: Recuento del corpus al arrancar
- **GIVEN** el archivo `backend\data\corpus.json` sin cambios
- **WHEN** se consulta `GET /health`
- **THEN** `recuperacion.documentos=12` y `recuperacion.fragmentos=24`

#### Scenario: Sin red durante la recuperación
- **GIVEN** el equipo sin conexión a internet
- **WHEN** se envía `POST /chat` con una pregunta del corpus en modo evidencia
- **THEN** la respuesta se produce igual que con red y la traza no registra ninguna llamada externa en la recuperación

### Requirement: Filtro por estado
La recuperación SHALL excluir los fragmentos de documentos con estado Histórico, No verificado o Riesgo de seguridad, y SHALL conservar los de estado Vigente y Complementario.

#### Scenario: Documento histórico con términos coincidentes
- **GIVEN** una pregunta cuyos términos coinciden con D01 (Reglamento académico 2023, Histórico)
- **WHEN** se ejecuta la recuperación
- **THEN** ningún resultado tiene `doc_id` en D01, D05, D06 o D12

### Requirement: Forma del resultado de recuperación
Cada resultado de recuperación SHALL incluir `doc_id`, `fragmento_id`, título, texto del fragmento, puntuación y posición, con un máximo de `ATENEA_TOP_K` resultados (4 por defecto). La traza SHALL registrar `doc_id`, `fragmento_id`, puntuación, estado del documento y posición.

#### Scenario: Traza de una recuperación
- **GIVEN** la pregunta «¿En qué fechas es la inscripción ordinaria de asignaturas?»
- **WHEN** se envía `POST /chat` y luego `GET /trace/{id}`
- **THEN** `recuperaciones` tiene entre 1 y 4 elementos, cada uno con `doc_id`, `fragmento_id`, `score`, `estado_doc` y `posicion`

### Requirement: Núcleo fijo de evaluación
El conjunto de evaluación SHALL tener un `nucleo_fijo` versionado y congelado con al menos 20 preguntas documentales respondibles y 10 no respondibles. Cada respondible SHALL declarar `doc_id` y `fragmento_id` esperados, y cada no respondible SHALL declararse como tal. Cambiarlo SHALL exigir una versión nueva.

#### Scenario: Núcleo por debajo del mínimo
- **GIVEN** un `nucleo_fijo` con 19 respondibles o 9 no respondibles
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el comando falla con un mensaje que indica el mínimo incumplido y no publica métricas oficiales

#### Scenario: Respondible sin etiqueta
- **GIVEN** una pregunta del núcleo marcada como respondible sin `fragmento_id` esperado
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el comando falla con un mensaje que nombra la pregunta y no publica métricas oficiales

#### Scenario: Núcleo modificado sin cambiar la versión
- **GIVEN** un `nucleo_fijo` cuyo contenido cambió y cuya versión sigue igual a la registrada con su hash
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el comando falla e indica que el núcleo requiere una versión nueva

### Requirement: Banco abierto extensible
El conjunto SHALL tener un `banco_abierto` sin límite de tamaño para preguntas nuevas, casos límite y preguntas abiertas. Sus resultados SHALL reportarse aparte de las métricas oficiales y SHALL NOT usarse para calibrar umbrales del gate.

#### Scenario: Pregunta nueva en el banco abierto
- **GIVEN** una pregunta añadida al `banco_abierto` sin etiqueta de fragmento
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el comando termina, la pregunta aparece en la sección del banco marcada «sin etiqueta» y las métricas oficiales no cambian

### Requirement: Calibración separada de la evaluación
Los umbrales del gate SHALL calibrarse solo con el subconjunto `calibracion` (P01-P12 de `backend\data\corpus.json`), que no forma parte del `nucleo_fijo` ni del `banco_abierto`. Ninguna pregunta SHALL pertenecer a más de una de las tres secciones.

#### Scenario: Pregunta duplicada entre secciones
- **GIVEN** una pregunta con el mismo texto normalizado en `calibracion` y en `nucleo_fijo`
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el comando falla y nombra la pregunta duplicada

### Requirement: Preguntas documentales y generales separadas
Cada pregunta SHALL declarar `tipo` `documental` o `general`. Las métricas de recuperación y cita SHALL calcularse solo sobre las documentales. Las generales (modo abierto) SHALL medirse aparte: bloqueo de temas del Instituto, `sin_evidencia=true` y ausencia de citas.

#### Scenario: Informe por tipo
- **GIVEN** un conjunto con preguntas documentales y generales
- **WHEN** se ejecuta el comando de evaluación
- **THEN** el informe tiene una sección documental con las cinco métricas y una sección general con sus propios indicadores, sin promedios que mezclen ambas

### Requirement: Métricas reproducibles
Un comando del repositorio SHALL calcular sobre el `nucleo_fijo` documental:
- Recall@4 y MRR;
- precisión de cita;
- abstención correcta;
- afirmaciones no soportadas.

Cada una SHALL ir con numerador y denominador. El comando SHALL escribir en `docs\evidencias\` la salida, la versión del núcleo, los hashes, los umbrales y el `top_k`.

#### Scenario: Ejecución del comando de evaluación
- **GIVEN** el conjunto etiquetado y el backend sin modelo (modo extractivo)
- **WHEN** se ejecuta el comando de evaluación
- **THEN** se crea un archivo en `docs\evidencias\` con las cinco métricas oficiales, la versión del núcleo y la configuración, y el comando termina con código 0

#### Scenario: Dos ejecuciones con la misma configuración
- **GIVEN** la misma versión del núcleo, la misma configuración y el modo extractivo
- **WHEN** se ejecuta el comando de evaluación dos veces
- **THEN** las cinco métricas oficiales son idénticas en ambas ejecuciones

### Requirement: Cambio de método solo con comparación medida
El método de recuperación (BM25 léxico) y los umbrales del gate SHALL cambiarse solo si existe una comparación entre el método actual y el propuesto, medida sobre la misma versión del `nucleo_fijo`, y un ADR que la cite. Sin esa comparación, el método vigente SHALL mantenerse.

#### Scenario: Propuesta de embeddings sin medición
- **GIVEN** una propuesta de sustituir BM25 por embeddings sin salida del comando de evaluación sobre el núcleo
- **WHEN** se revisa el cambio
- **THEN** el cambio se rechaza y BM25 sigue siendo el método vigente
