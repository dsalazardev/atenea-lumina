# Verificación del proveedor remoto · OpenCode Go

**Versión:** 1.1 · 2 de diciembre de 2026, 20:21 (-05).
**Qué cambió:** se reejecutó la llamada autenticada del CLI con Go y se registró la salida real (`text: ok`, `cost: 0`, 9.820 tokens de entrada y 3 de salida, 1.920 de caché); las llamadas 3 y 5 por `curl` siguen pendientes porque la clave no está exportada.

## Contexto de ejecución

- La clave no estaba visible como variable de entorno en el proceso de esta sesión: `env` y PowerShell no mostraron variables `OPENCODE*` ni `*API_KEY*`.
- La llamada autenticada se hizo con el CLI de OpenCode, que tiene **OpenCode Go** almacenado (`opencode auth list` muestra `OpenCode Go stored`). No se extrajo, imprimió ni escribió la clave. La llamada 6 se reejecutó el 2 dic a las 20:21 y respondió `ok` con costo 0.
- Las llamadas `curl` sin autenticación servieron para comprobar que las rutas existen y qué exigen. Las llamadas autenticadas por `curl` quedan pendientes de repetir cuando la clave esté exportada en el entorno.

## Llamadas ejecutadas

| # | Llamada | Ruta | Cabeceras | HTTP | Resultado |
|---|---|---|---|---|---|
| 1 | `GET /models` pay-as-you-go, sin clave | `https://opencode.ai/inference/openai/v1/models` | ninguna | 200 | Lista de modelos; incluye `deepseek-v4.1-flash` y `deepseek-v4.1-flash-free` |
| 2 | `GET /models` Go, sin clave | `https://opencode.ai/inference/go/openai/v1/models` | ninguna | 200 | Lista de Go; incluye `id=deepseek-v4.1-flash`, `name=DeepSeek V4.1 Flash 1017`, `canonical_id=deepseek/deepseek-v4.1-flash-1017` |
| 3 | `POST /chat/completions` pay-as-you-go, sin clave | `https://opencode.ai/inference/openai/v1/chat/completions` | `Content-Type: application/json` | 401 | `{"type":"error","error":{"type":"AuthError","message":"Missing API key."}}` |
| 4 | `POST /chat/completions` Go, sin clave y sin sesión | `https://opencode.ai/inference/go/openai/v1/chat/completions` | `Content-Type: application/json` | 400 | `{"type":"error","error":{"type":"MissingSessionID","message":"Request is missing x-opencode-session and cannot be routed efficiently..."}}` |
| 5 | `POST /chat/completions` Go, sin clave y con sesión | `https://opencode.ai/inference/go/openai/v1/chat/completions` | `Content-Type: application/json`, `x-opencode-session: atenea-doc-check-20261203`, `User-Agent: ATENEA-Lumina/1.1` | 401 | `{"error":{"type":"authentication_error","message":"OpenCode Go requires an API key"}}` |
| 6 | CLI autenticado con Go | `opencode run -m opencode-go/deepseek-v4.1-flash --format json "responde solo: ok"` | sesión del CLI + auth almacenada | 200 (CLI) | `text: "ok"`, `cost: 0`, tokens 9.820 entrada / 3 salida, caché leída 1.920 |

## Objeto del modelo devuelto por `/go/openai/v1/models`

```json
{
  "id": "deepseek-v4.1-flash",
  "name": "DeepSeek V4.1 Flash 1017",
  "canonical_id": "deepseek/deepseek-v4.1-flash-1017",
  "description": "October 17 update of DeepSeek V4.1 Flash with improved reasoning, coding, agentic tasks, and visual understanding",
  "release_date": "2026-10-17",
  "last_updated": "2026-10-17",
  "capabilities": {
    "tools": { "supported": true },
    "reasoning": { "supported": true },
    "structured_output": true
  }
}
```

## Conclusión

1. La ruta `https://opencode.ai/inference/go/openai/v1` **existe** y es la correcta para OpenCode Go; no es un 404.
2. El ID que se usa en la API es `deepseek-v4.1-flash`; el nombre es **DeepSeek V4.1 Flash 1017** y el checkpoint es `deepseek/deepseek-v4.1-flash-1017`.
3. `x-opencode-session` es **obligatoria**: sin ella, Go responde 400 `MissingSessionID` antes de comprobar la clave.
4. La autenticación es **obligatoria**: con sesión y sin clave, Go responde 401 `OpenCode Go requires an API key`.
5. Con la autenticación de Go almacenada en el CLI, el modelo respondió `ok`; el costo reportado fue 0 dentro del allowance.
6. **Pendiente:** repetir las llamadas 3 y 5 con `curl` y `Authorization: Bearer $OPENCODE_API_KEY` cuando la clave esté exportada en el entorno. No se hizo porque la variable no estaba visible en este proceso y no se extrajo la credencial del CLI. La llamada 6 (CLI) quedó verificada el 2 dic a las 20:21 con salida real: `docs/evidencias/opencode_cli_go_2026-12-02.txt`.

**Regla de seguridad:** no se imprimió, escribió ni almacenó ninguna clave; los cuerpos de error y el objeto del modelo no la contienen.
