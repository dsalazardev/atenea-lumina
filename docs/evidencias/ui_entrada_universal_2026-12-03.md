# Interfaz: entrada universal y modo Auto (tarea 12.3)

Fecha: 2026-12-03, hacia las 10:25 UTC.

## Entorno
- Servidor de prueba `http://127.0.0.1:8001`:
  - `ATENEA_ROUTER_MODE=auto`;
  - `ATENEA_REMOTE_ENABLED=true`, con la clave de `backend\.env`, cargada dentro del proceso y nunca impresa;
  - `ATENEA_LOCAL_PRESUPUESTO_TOKENS=100`, para forzar DeepSeek en las preguntas generales.
- llama-server propio en 9932. No se usaron el 8000 ni el 9931.
- `frontend/dist` compilado con `npm run build` (salida 0) y `npm run check` (salida 0).
- Playwright, ventana de 420 x 900 px. Los mensajes se escribieron con el teclado y se enviaron con Ctrl+Enter.

## Resultados

| Mensaje (modo Auto) | Línea de metadatos | Motivo visible | Etiqueta sin evidencia | Cita | Panel de fuentes |
|---|---|---|---|---|---|
| Holaaa | Reglas · conversacional · 2 ms · modo: auto | no | no | no | oculto |
| asdf | Reglas · reglas · 4 ms · modo: auto (aclaración) | no | no | no | oculto |
| ¿Cuál es la capital de Francia? | DeepSeek (remoto) · deepseek-v4.1-flash · 2516 ms · modo: auto | «La pregunta superó el presupuesto del modelo local; respondió DeepSeek.» | «DeepSeek (remoto) · sin evidencia documental.» | no | oculto |
| hola, ¿cuánto cuesta homologar? | Local · extractivo · 5 ms | abstención: «Ningún documento vigente sostiene la respuesta.» | no | no | oculto |
| ¿Cuánto tarda la emisión de un certificado de estudios? | Local · qwen2.5-0.5b-instruct-q8_0 · 1338 ms | no | no | D09 | visible |
| Búscalo en internet | Reglas · reglas · 4 ms | límite: «ATENEA no tiene acceso a internet.» | no | no | oculto |
| ¿Cuál es la capital de Italia? (respuesta `/chat` simulada con `desenlace=local_rechazado`) | Local · qwen2.5-0.5b-instruct-q8_0 · 900 ms | «El modelo local respondió, pero no pasó el filtro (señal: no_responde).» | no | no | oculto |

## Comprobaciones
- **Estado inicial:**
  - modo elegido `auto`;
  - estado vacío visible, con 4 sugerencias, entre ellas «¿Qué puedo preguntar?».
- **Selector con teclado:**
  - con el foco en Auto, la flecha derecha elige Evidencia y el aviso cambia;
  - otra flecha elige Abierto;
  - dos flechas izquierdas vuelven a Auto.
- **Carga y foco:**
  - `aria-busy="true"` en la conversación durante cada carga y `false` al terminar;
  - el foco pasa a «Respuesta de ATENEA».
- **Textos:** «modelo no disponible» no aparece en ningún turno.
- **Ancho:** `scrollWidth` 405 frente a `innerWidth` 420, sin desplazamiento horizontal. Captura: `ui_420_entrada_universal_2026-12-03.png`.
- **Consola:** 0 errores y 0 avisos (`browser_console_messages`).
- **Red:** todas las peticiones fueron a `http://127.0.0.1:8001`: `/`, `/_astro/*.css`, `/_astro/*.js`, `/health` y `/chat`.

## Límite de esta prueba
El caso `local_rechazado` de la interfaz usa una respuesta de `/chat` simulada con el contrato real. El backend con un local que se rechaza está probado en `test_entrada_universal.py::test_local_rechazado_sin_remoto_informa_el_modelo_local_no_no_disponible`. En la sesión real no se obtuvo un rechazo del local: Qwen respondió «La capital de Francia es París.» y pasó el filtro (`entrada_universal_auto_2026-12-03.json`).
