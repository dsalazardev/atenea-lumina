# Interfaz: 420 px, teclado y red (tareas 9.3, 10.1 y 10.2)

Fecha: 2026-12-03, entre 06:37 y 06:42 UTC. Entorno:
- servidor de prueba `http://127.0.0.1:8001` con `ATENEA_ROUTER_MODE=local_only` y el remoto deshabilitado;
- llama-server propio en 9932 (Qwen2.5-0.5B-Instruct Q8_0);
- `frontend/dist` compilado con `npm run build`; salida en `frontend_check_build_2026-12-03.txt`;
- navegador controlado con Playwright, ventana de 420 x 900 px.

## 10.1 · 420 x 900 sin desplazamiento horizontal

| Estado | Resultado | `scrollWidth` / `innerWidth` | Captura |
|---|---|---|---|
| Estado vacío | «12 documentos locales» (desde `/health`), 3 sugerencias, 3 escenarios | 405 / 420 | `ui_420_0_estado_vacio_2026-12-03.png` |
| Respuesta con cita y fuentes (escenario 1) | cita D09 (D09-S2); 4 fuentes, 1 citada | 405 / 420 | `ui_420_1_cita_y_fuentes_2026-12-03.png` |
| Abstención (cafetería) | motivo `sin_evidencia`; «Sin fuentes para esta respuesta» | 405 / 420 | `ui_420_2_abstencion_abierto_aprobacion_2026-12-03.png` |
| Modo abierto sin evidencia (fotosíntesis, local real) | «Local · sin evidencia documental.»; sin cita ni fuentes | 405 / 420 | ídem |
| Aprobación (escenario 2) | panel «Aprobación humana requerida» visible | 405 / 420 | ídem |

`scrollWidth` (405) no supera `innerWidth` (420). La diferencia de 15 px es la barra de desplazamiento vertical.

Hallazgo: en modo abierto, el modelo local de 0,5B respondió que en la fotosíntesis «los animales y los seres vivos absorben luz solar». Es un error factual. La interfaz la marca como «Local · sin evidencia documental», pero las señales de D7 no detectan errores factuales.

## 10.2 · Solo teclado

Teclas usadas: Tab, Espacio, Enter y Ctrl+Enter. El texto se introdujo en el área enfocada sin ratón. Orden de foco registrado con `focusin`:

| # | Acción | Tecla | Resultado |
|---|---|---|---|
| 1 | Recorrer sugerencias y escenarios | Tab x6 | foco visible en cada botón |
| 2 | Activar el modo abierto | Tab, Espacio | `modo-abierto` activado; aviso «Modo abierto: …» |
| 3 | Volver al modo evidencia | Espacio | desactivado |
| 4 | Escribir la pregunta | Tab + texto | «¿En qué horario atiende la biblioteca?» |
| 5 | Enviar | Tab, Enter | `aria-busy` de la conversación: `true` y después `false` |
| 6 | Foco en la respuesta | (automático) | foco en «Respuesta de ATENEA»; cita D11 (D11-S2) |
| 7 | Recorrer fuentes | Tab | región «Fuentes del Instituto»: D11-S2 citada, D11-S1 consultada |
| 8 | Abrir la traza | Tab, Enter | `<details>` abierto; traza cargada con los pasos validar, enrutar, recuperar, gate, verificar_cita, generar, filtro_salida y citar |
| 9 | Escribir y enviar el escenario 2 | Tab x3 + texto, Ctrl+Enter | panel de aprobación visible; foco en la respuesta |
| 10 | Denegar | Tab x3, Enter | «Acción denegada: no se ejecutó nada.»; el foco pasa al resultado |

Errores de consola en toda la sesión: 0 (`browser_console_messages`, nivel `error`).

Cambio hecho para este punto: el panel de fuentes es una región enfocable (`role="region"`, `aria-label="Fuentes del Instituto"`, `tabindex="0"`) con foco visible.

## 9.3 · Sin peticiones a otro origen ni apariencia de búsqueda web

Peticiones registradas en la sesión de 10.1, incluidos los recursos estáticos: todas a `http://127.0.0.1:8001`.
- `GET /`
- `GET /_astro/index.CQs5JsYO.css`
- `GET /_astro/index.astro_astro_type_script_index_0_lang.BEq6wXBH.js`
- `GET /health` (cada 15 s)
- `POST /chat`

No hubo peticiones a CDN ni a fuentes o imágenes externas. `grep` de `http://` y `https://` en `frontend/dist`: sin coincidencias.

Texto visible probado con `/internet|\bweb\b|google|buscar en la red/i` sobre `document.body.innerText`: `false`. El pie de página dejó de decir «Modo local sin internet». Ahora dice «Consulta los documentos locales del Instituto».
