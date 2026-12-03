# Frontend como chat: verificación (2026-12-03)

## Entorno
- Servidor de prueba `http://127.0.0.1:8001`:
  - `ATENEA_ROUTER_MODE=local_only` y `ATENEA_REMOTE_ENABLED=false`, sin llamadas remotas;
  - llama-server propio en 9932;
  - base SQLite temporal.
- No se usaron el 8000 ni el 9931. El backend no cambió: los únicos archivos modificados están en `frontend\src`, y `frontend\dist` se generó con `npm run build`.
- `npm run check` salió 0 y `npm run build` salió 0. `dist` no contiene ninguna URL `http(s)://`.
- Playwright (Chromium) a 420 x 900 y 1280 x 800.

## Resultados (modo Auto salvo que se indique)
| Mensaje | Burbuja de ATENEA (línea de metadatos) | Adjuntos |
|---|---|---|
| hola | Reglas · conversacional · 6 ms · Modo Auto | ninguno |
| Holaa | Reglas · conversacional · 6 ms · Modo Auto | ninguno |
| ¿Qué puedo preguntar? | Reglas · sugerencias · 7 ms · Modo Auto | ninguno |
| ¿Cuál es la capital de Francia? | Local · qwen2.5-0.5b-instruct-q8_0 · 1182 ms · Modo Auto | etiqueta «Sin evidencia documental» |
| ¿Cuánto cuesta homologar? | Local · extractivo · 16 ms · Modo Auto | abstención: «Ningún documento vigente sostiene la respuesta.» |
| ¿Cuánto tarda la emisión de un certificado de estudios? | Local · qwen2.5-0.5b-instruct-q8_0 · 1625 ms · Modo Auto | cita D09 (D09-S2) y Fuentes del Instituto (4) dentro de la burbuja |
| Correo a secretaria@horizonte.example (dos veces) | Reglas | hoja de aprobación modal: primero Aprobar (ejecutada, simulada), luego Escape, reabrir desde la burbuja y Denegar |

## Comprobaciones
- **Posición de las burbujas:** la del usuario queda a la derecha (borde derecho en 393-408 px de 420) y la de ATENEA a la izquierda (borde izquierdo en 12 px).
- **Ancho:** `scrollWidth` 420 frente a `innerWidth` 420 en todos los pasos, sin desplazamiento horizontal.
- **Compositor:** siempre visible. A 420 px ocupa de 780 a 900 px de alto; a 1280 px termina en 800 de 800.
- **Escritorio:** el chat queda centrado con `max-width` 920 px (izquierda 180, ancho 920).
- **Carga:**
  - mientras espera, `aria-busy="true"`, el botón Enviar, los radios, los chips y «Nueva conversación» quedan deshabilitados, y se ve la burbuja «Pensando...»;
  - al terminar, `aria-busy="false"` y el foco pasa a «Respuesta de ATENEA».
- **Doble envío:** un segundo Ctrl+Enter inmediato no crea otro turno.
- **Modo:**
  - Auto es el modo inicial;
  - con el teclado, la flecha derecha pasa a Evidencia y luego a Abierto, y otra vuelve a Auto;
  - el aviso y la cabecera cambian en cada paso.
- **Traza:** se abre con Enter (carga JSON de `/trace`) y se cierra con Espacio.
- **Aprobación:**
  - la hoja es un `<dialog>` modal y el foco va a su título;
  - Tab, Tab llega a Aprobar;
  - el resultado se anuncia y la burbuja del turno guarda el estado: «Correo aprobado y ejecutado (simulado).» y «Correo denegado: no se ejecutó nada.».
- **Respuesta sin campo `modo`:** la respuesta de `/chat` se simuló con `page.route`, sin tocar el 8000. La línea de metadatos muestra «Modo no informado».
- **Mensaje vacío con Ctrl+Enter:**
  - el 400 real `mensaje_vacio` aparece en el compositor y se retira la burbuja;
  - la consola registra solo el aviso propio del navegador por ese 400, provocado a propósito; no hay ningún error de JavaScript;
  - en el flujo normal hay 0 errores.
- **Red:** todas las peticiones, estáticas y de API, fueron a `http://127.0.0.1:8001`.
- **View Transitions:**
  - en 6 interacciones se registraron 5 llamadas a `document.startViewTransition`;
  - con `prefers-reduced-motion: reduce` hubo 0 llamadas y el cambio se aplicó sin animación.
- **9 casos** (`casos_pruebas.py --url http://127.0.0.1:8001`): 9 verdes, 0 parciales y 0 rojos (`casos_pruebas_8001.txt`).

## Capturas
- `01_vacio_420.png`
- `02_cita_fuentes_420.png`
- `03_traza_abierta_420.png`
- `04_general_y_abstencion_420.png`
- `05_modo_auto_teclado_420.png`
- `06_aprobacion_hoja_420.png`
- `07_aprobacion_ejecutada_420.png`
- `08_correo_denegado_burbuja_420.png`
- `09_vacio_1280.png`
- `10_conversacion_1280.png`
