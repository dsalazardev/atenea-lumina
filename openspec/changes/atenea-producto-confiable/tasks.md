# Tasks · atenea-producto-confiable

Reglas para todas las tareas:
- Todo se hace después del Demo Day (3 de diciembre de 2026, 09:00).
- **Marcar:** una tarea se marca solo con el comando ejecutado y su salida real registrada.
- **Clave:**
  - ninguna salida contiene la clave, la sesión ni la URL con credenciales; las comprobaciones de la clave son booleanas;
  - los tests usan solo claves ficticias generadas en la prueba y servidores falsos en 127.0.0.1;
  - la clave real solo se usa en la tarea 7.2.
- **Datos personales:** todos los datos de las pruebas son ficticios (dominio `ejemplo.test`, números inventados).
- **El remoto** se describe como «no verificado» hasta que la tarea 7.2 registre una llamada real con éxito.
- **pytest:** siempre se ejecuta desde `backend\` con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal>`, porque sin `--basetemp` puede fallar al limpiar `pytest-current` por permisos de Windows.
- **Al terminar cada grupo:**
  - `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal>` sigue en verde;
  - `backend\.venv\Scripts\python.exe backend\scripts\casos_pruebas.py --url <puerto>` sigue en 9 VERDE.
- No se edita `openspec\changes\demo-day-3-escenarios`, `AGENTS.md` ni la carpeta A.

## 0. Preparación

- [x] 0.1 Crear un respaldo comprimido de `backend\app`, `backend\tests`, `backend\scripts`, `backend\data\corpus.json` y `frontend\src` fuera del repositorio. Verificar con `Test-Path` que el archivo existe antes de cambiar código.

## 1. Línea base real de citas y abstención

- [x] 1.1 Archivar en `docs\evidencias\` la salida de `casos_pruebas.py --url <puerto>` y de `casos_pruebas.py --calibrar`, con fecha y configuración. Verificar que el archivo contiene el resumen de los 9 casos y la línea «Respondibles contestadas»; se registran los valores que salgan, no los esperados.
- [x] 1.2 Registrar en el mismo archivo la línea base heredada (0/12 citas válidas, 4/4 fallos de abstención), citando las filas de `docs\PRUEBAS.md`, sin reejecutar los cuadernos de A. Verificar que cada cifra tiene ruta de origen.

## 2. Conjunto de evaluación y métricas

- [x] 2.1 Crear `backend\data\evaluacion.json` con las secciones `calibracion` (P01-P12 con `tipo`, `doc_esperado` y `fragmento_esperado` justificados en `nota`), `nucleo_fijo` y `banco_abierto`. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k evaluacion` que las secciones son disjuntas y que todo fragmento esperado existe y está vigente.
- [x] 2.2 Fijar y versionar el núcleo v1: al menos 20 respondibles y 10 no respondibles documentales, más preguntas generales en su propio `tipo`, redactadas y congeladas antes de ejecutar el comando, con `version_nucleo=1` y `hash_nucleo`. Verificar con un test que cuenta los mínimos y comprueba el hash.
- [x] 2.3 Crear el comando de evaluación en `backend\scripts\`:
  - en proceso y extractivo por defecto;
  - calcula las cinco métricas oficiales sobre el núcleo documental;
  - reporta aparte el banco abierto y las generales;
  - falla si falta una etiqueta, si no se llega al mínimo o si el hash cambió sin subir la versión.

  Verificar con tests de los tres fallos (`pytest ... --basetemp <ruta_temporal> -k evaluacion`) y con dos ejecuciones que escriben JSON y CSV idénticos en `docs\evidencias\`.

## 3. Verificación de la cita contra el corpus

- [x] 3.1 Implementar el verificador de cita (el par documento/fragmento existe y su estado es vigente o complementario), el motivo `cita_no_verificada` y el paso de traza `verificar_cita`. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k cita`, con casos para `D99-S1` y para D06, que se abstienen sin texto de D06.
- [x] 3.2 Ejecutar el comando de evaluación y registrar «citas inválidas» del núcleo en `docs\evidencias\`. Verificar que el valor es 0 o, si no lo es, que se abre un hallazgo con las preguntas afectadas.

## 4. Filtro de cifras, fechas y documentos

- [x] 4.1 Ampliar el filtro de salida a meses, años y menciones de documentos distintos del citado, manteniendo la equivalencia entre palabras y dígitos. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k filtro`, con casos para:
  - «20 días» frente a «quince»;
  - «30 de marzo» sin soporte;
  - «15» frente a «quince», que se acepta;
  - la mención a D99 eliminada.
- [x] 4.2 Ejecutar el comando de evaluación en extractivo y con el modelo local, y registrar «afirmaciones no soportadas» y la cobertura de respondibles del núcleo antes y después del filtro. Verificar que el archivo de evidencia contiene ambas ejecuciones.

## 5. Router local_only y modo evidencia

- [x] 5.1 Extraer la decisión de proveedor de `flujo._responder_abierto` a un router con el paso de traza `router`, y añadir tests para:
  - el modo por defecto;
  - `local_only` con el remoto marcado como habilitado;
  - el modo evidencia con el router en `auto` y en `remote_only`.

  Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k router` que el servidor falso no recibe peticiones.
- [x] 5.2 Añadir la columna `consultas.modo` con una migración aditiva. Verificar con un test (`pytest ... --basetemp <ruta_temporal> -k migracion`) que una base con el esquema anterior se abre y que las consultas nuevas guardan el modo.

## 6. Datos personales, señales de calidad y router con servidor falso

- [x] 6.1 Ampliar el enmascaramiento (correo, teléfono, documento, dirección y nombre tras «me llamo», «soy», «mi nombre es» o «de parte de») y aplicarlo antes de construir el cuerpo remoto y antes de escribir en SQLite. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k pii` y datos ficticios que ni el cuerpo recibido por el servidor falso ni `/trace` ni los bytes del archivo SQLite contienen el dato original.
- [x] 6.2 Implementar las señales de calidad (`vacia`, `truncada`, `repetitiva`, `larga`, `referencia_documento`, `dato_institucional` y `no_responde`) y leer `finish_reason`:
  - comprobar con llama-server si envía `finish_reason`;
  - fijar `ATENEA_SENAL_REPETICION_MIN` a partir de salidas registradas y anotar su origen en `docs\evidencias\`.

  Verificar con tests unitarios por señal (`pytest ... --basetemp <ruta_temporal> -k senal`).
- [x] 6.3 Implementar `auto` (se ejecuta después de 7.1, que mide el presupuesto; ningún valor se fija sin esa medición):
  - el local primero si cabe en `ATENEA_LOCAL_PRESUPUESTO_TOKENS`, o si la variable no está;
  - el remoto si se excede el presupuesto o si el local se rechaza;
  - si se excede el presupuesto y el remoto no está disponible, el local, con el motivo `presupuesto_excedido_sin_remoto`;
  - validar la salida remota;
  - nunca volver al local después del remoto.

  Reescribir los tests de `test_remoto_dotenv.py` que esperan remoto primero. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k auto` cada fila `auto` de la tabla de D8 del design.
- [x] 6.4 Implementar `remote_only` sin local: remoto no configurado, bloqueado, con error o con la salida rechazada → mensaje controlado, y el local nunca se llama. Cambiar el texto del mensaje controlado al texto neutral del spec `modo-abierto` y actualizar `test_conversacion.py`. Verificar con `pytest ... --basetemp <ruta_temporal> -k "remote_only or conversacion"`.
- [x] 6.5 Añadir el `User-Agent` propio (ARQUITECTURA §8.1). Verificar con el servidor falso que la cabecera llega y que la búsqueda booleana de la clave ficticia en logs, SQLite, `/health`, `/trace` y errores sigue dando falso (`pytest ... --basetemp <ruta_temporal> -k clave`).

## 7. Medición del presupuesto y prueba real de OpenCode Go

- [x] 7.1 Medir el presupuesto local:
  - comprobar si llama-server ofrece `POST /tokenize`;
  - registrar la latencia y las señales de la salida local para entradas de tamaños crecientes, por debajo del contexto `-c 4096` de `arrancar_demo.ps1`;
  - proponer el valor de `ATENEA_LOCAL_PRESUPUESTO_TOKENS` con su justificación.

  Verificar que `docs\evidencias\presupuesto_local_<fecha>.json` contiene las mediciones, la configuración de llama-server y el valor propuesto. Ningún valor se fija sin esa medición.
- [x] 7.2 Prueba real:
  - exportar la clave solo en el entorno del proceso (nunca impresa) y arrancar con `ATENEA_ROUTER_MODE=remote_only` y `ATENEA_REMOTE_ENABLED=true`;
  - enviar en modo abierto una pregunta corta fuera del corpus («¿Qué es la fotosíntesis?»);
  - registrar en `docs\evidencias\opencode_go_app_<fecha>.json` la fecha, el HTTP, la latencia, `proveedor` y `modelo`, sin cabeceras ni URL.

  Verificar con una búsqueda booleana que la clave y la sesión no están en ese archivo ni en el log del servidor.
- [x] 7.3 Si la llamada de 7.2 falla, registrar el código (`remoto_auth`, `remoto_limite`, `remoto_error` o `remoto_timeout`) y dejar el remoto como «no verificado». Verificar que `/health` muestra `ultimo_error` con ese código y que la respuesta fue el mensaje controlado.

## 8. Intención «¿qué puedo preguntar?»

- [x] 8.1 Añadir la intención `sugerencias` por reglas para «¿Qué puedo preguntar?», «¿Qué preguntas puedo hacer?», «dame ejemplos» y «no sé qué preguntar», con una lista fija de ejemplos respondibles tomados del núcleo. Verificar con `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k sugerencias`, en ambos modos y con los tres routers: `proveedor="reglas"`, sin recuperaciones ni inferencias.
- [x] 8.2 Añadir un test que envíe cada pregunta de ejemplo en modo evidencia y exija cita, y otro que compruebe que «¿Qué puedo preguntar sobre la homologación?» sigue siendo consulta documental. Verificar con `pytest ... --basetemp <ruta_temporal> -k sugerencias`.

## 9. Interfaz de chat con fuentes

- [x] 9.1 Reorganizar la interfaz en `frontend\src`:
  - `Conversacion.astro` con los mensajes;
  - indicador «12 documentos locales» desde `/health`;
  - estado vacío con sugerencias, incluida «¿Qué puedo preguntar?»;
  - estado del modo, carga y traza por mensaje;
  - sin dependencias nuevas.

  Verificar con `npm run check` y `npm run build` (`ASTRO_TELEMETRY_DISABLED=1`) con salida 0.
- [x] 9.2 Añadir `fuentes[]` obligatorio:
  - modelo `Fuente` en `schemas.py` y en `tipos.ts`;
  - construcción en el flujo con los invariantes de D14;
  - `Fuentes.astro` con el panel «Fuentes del Instituto» (citada frente a consultadas, «Sin fuentes para esta respuesta» si la lista está vacía).

  Verificar con un test de contrato (`.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal> -k fuentes`) para respuesta con evidencia, abstención, modo abierto y reglas, con `npm run check` y con los 9 casos en VERDE.
- [x] 9.3 Comprobar en el navegador que no hay peticiones a otro origen ni textos que sugieran búsqueda web. Verificar con el registro de red y la consola sin errores de CSP.

## 10. 420 px y accesibilidad

- [x] 10.1 A 420 x 900 px: sin desplazamiento horizontal con una respuesta con cita y fuentes, una abstención, una respuesta remota o local sin evidencia (con proveedor simulado) y una aprobación. Verificar con `document.documentElement.scrollWidth <= innerWidth` y capturas en `docs\evidencias\`.
- [x] 10.2 Solo con teclado: activar el modo, escribir, enviar, abrir la traza, recorrer el panel de fuentes y aprobar o denegar. El foco pasa a la respuesta y el área tiene `aria-busy` durante la carga. Verificar con una lista de comprobación en `docs\evidencias\` y 0 errores de consola.

## 11. Documentación y validación final

- [x] 11.1 Actualizar `docs\ARQUITECTURA.md`:
  - `modo` y `fuentes` en §5.1;
  - umbrales del gate;
  - ADR-09 enmendado por ADR-16 y ADR-11 enmendado por ADR-14;
  - ADR-13 a ADR-16;
  - `ATENEA_LOCAL_PRESUPUESTO_TOKENS` en §8.1;
  - la tabla de desfases del design.

  Verificar que cada cifra nueva cita su archivo de `docs\evidencias\`.
- [x] 11.2 Actualizar `docs\PRUEBAS.md` con los estados medidos: contrato HTTP y calidad documental por separado, y el remoto como verificado solo si existe la evidencia de 7.2. Verificar que ningún VERDE carece de evidencia ejecutada.
- [x] 11.3 Ejecutar:
  - `.venv\Scripts\python.exe -m pytest tests -q --basetemp <ruta_temporal>` (desde `backend\`);
  - `casos_pruebas.py`;
  - el comando de evaluación;
  - `openspec validate atenea-producto-confiable --strict`.

  Verificar que las cuatro salidas quedan registradas y que `demo-day-3-escenarios`, `AGENTS.md` y A no cambiaron (fecha de modificación).

## 12. Entrada universal y modo auto

- [x] 12.1 Clasificar toda entrada no vacía por reglas antes del RAG, con saludos tolerantes, sugerencias, aclaración e internet como límite, según el spec `entrada-universal`. Verificar con `tests\test_entrada_universal.py` y `tests\test_conversacion.py` (pytest con `--basetemp`).
- [x] 12.2 Añadir `modo="auto"` (institucional → RAG; general → router) y los campos `modo`, `desenlace`, `motivo_proveedor` y `fallback`. Distinguir `local_rechazado` de `no_disponible` y conservar el modelo remoto en sus errores. Verificar con los tests de router, remoto y entrada universal.
- [x] 12.3 En la interfaz:
  - selector Auto, Evidencia y Abierto, con Auto por defecto;
  - proveedor, modelo, latencia y modo en cada respuesta;
  - el motivo real del proveedor;
  - el panel de fuentes solo si hay fuentes;
  - sugerencias enviadas en Auto.

  Verificar con `npm run check`, `npm run build`, 420 px, teclado y 0 errores de consola.
- [x] 12.4 Comprobar en un servidor real en el puerto 8001 con `auto` y el remoto habilitado:
  - Holaaa, asdf, capital de Francia, costo, internet y una pregunta que fuerce DeepSeek;
  - los 9 casos en VERDE.

  Registrar la evidencia sin secretos en `docs\evidencias\`. Si no hay internet o clave, registrar el remoto como «no verificado».

## Workflow follow-up

- No archivar este change hasta cerrar sus tareas y hasta decidir qué pasa con `demo-day-3-escenarios`.
- Si `demo-day-3-escenarios` se archiva antes, revisar este change para convertir en `MODIFIED` los refinamientos de `consulta-con-evidencia` y `limite-declarado` que describe `proposal.md`.
