# Spec Delta

## Purpose

Define cómo ATENEA reparte el trabajo entre el modelo local y el proveedor remoto. Cubre:
- los modos `local_only`, `auto` y `remote_only`;
- el remoto permitido solo en modo abierto;
- la selección dinámica y observable en `auto`, por presupuesto de tokens y calidad de la salida;
- el enmascaramiento de datos personales;
- el estado sin secretos;
- la prueba real obligatoria.

## ADDED Requirements

### Requirement: Modos del router
El router SHALL aceptar `ATENEA_ROUTER_MODE` con los valores `local_only`, `auto` y `remote_only`. Si la variable falta, el modo SHALL ser `local_only`. El remoto SHALL considerarse habilitado solo si `ATENEA_REMOTE_ENABLED=true` y el modo no es `local_only`.

#### Scenario: Sin variable de modo
- **GIVEN** un entorno sin `ATENEA_ROUTER_MODE` ni `ATENEA_REMOTE_ENABLED`
- **WHEN** se arranca la aplicación y se consulta `GET /health`
- **THEN** `router="local_only"` y `proveedores.remoto.habilitado=false`

#### Scenario: local_only con el remoto marcado como habilitado
- **GIVEN** `ATENEA_ROUTER_MODE=local_only`, `ATENEA_REMOTE_ENABLED=true` y una clave de prueba ficticia
- **WHEN** se envía `POST /chat` en modo abierto con una pregunta fuera del corpus
- **THEN** no se hace ninguna petición al remoto y `proveedores.remoto.estado="deshabilitado"`

### Requirement: Modo evidencia solo local
En modo evidencia, el sistema SHALL usar solo el proveedor local o la frase extractiva, en cualquier modo del router, y SHALL NOT enviar al remoto la pregunta, documentos, fragmentos, citas, trazas ni borradores de correo.

#### Scenario: Modo evidencia con el router en auto
- **GIVEN** `ATENEA_ROUTER_MODE=auto` y el remoto habilitado y configurado contra un servidor falso
- **WHEN** se envían en modo evidencia una pregunta respondible, una no respondible y una fuera del corpus
- **THEN** el servidor falso no recibe ninguna petición y ninguna respuesta tiene `proveedor="remoto"`

### Requirement: Remoto permitido en modo abierto
El remoto SHALL poder responder en modo abierto, con estas condiciones:
- solo cuando la consulta llega a generación sin evidencia;
- solo con el prompt de sistema general y la pregunta del usuario enmascarada;
- nunca con documentos, fragmentos, citas, trazas, correos ni borradores;
- solo si está habilitado.

Esta regla amplía ADR-09 (ADR-16 del design).

#### Scenario: Cuerpo de la petición remota
- **GIVEN** `remote_only`, el remoto configurado contra un servidor falso y la pregunta «¿Qué es la fotosíntesis?» en modo abierto
- **WHEN** se envía `POST /chat`
- **THEN** el servidor falso recibe exactamente dos mensajes (`system` y `user`), y ninguno contiene texto de los fragmentos del corpus ni identificadores `D01`-`D12`

#### Scenario: Tema del Instituto en modo abierto
- **GIVEN** `remote_only` y la pregunta «¿Cuál es el horario del gimnasio?» en modo abierto
- **WHEN** se envía `POST /chat`
- **THEN** la respuesta es la abstención y el servidor falso no recibe ninguna petición

### Requirement: remote_only sin respaldo local
Con `ATENEA_ROUTER_MODE=remote_only`, el modo abierto SHALL usar solo el remoto. Si el remoto no está configurado, está bloqueado, falla o su salida no pasa la validación, la respuesta SHALL ser el mensaje controlado del modo abierto, y SHALL NOT llamarse nunca al modelo local.

#### Scenario: Remoto caído en remote_only
- **GIVEN** `remote_only`, un servidor falso que responde 503 y un modelo local disponible
- **WHEN** se envía «¿Qué es la fotosíntesis?» en modo abierto
- **THEN** la respuesta es el mensaje controlado con `proveedor="remoto"`, el modelo remoto y `motivo_proveedor="remoto_error"`, y la traza no registra ninguna inferencia local

#### Scenario: Remoto sin clave en remote_only
- **GIVEN** `remote_only`, `ATENEA_REMOTE_ENABLED=true`, sin clave y un modelo local disponible
- **WHEN** se envía la misma pregunta en modo abierto
- **THEN** la respuesta es el mensaje controlado, no se hace ninguna petición al remoto y la traza no registra ninguna inferencia local

#### Scenario: Remoto bloqueado tras 401 en remote_only
- **GIVEN** `remote_only` y un servidor falso que responde 401
- **WHEN** se envían dos preguntas seguidas en modo abierto
- **THEN** ambas respuestas son el mensaje controlado, el servidor falso recibe una sola petición y el local no se llama

### Requirement: auto elige por presupuesto de tokens
En `auto` y modo abierto, el router SHALL estimar los tokens de entrada (prompt de sistema más pregunta) y sumar el máximo de salida del local. Si la suma cabe en `ATENEA_LOCAL_PRESUPUESTO_TOKENS`, SHALL intentar primero el local; si lo supera, SHALL ir al remoto. Sin la variable, no SHALL aplicarse presupuesto (local primero).

#### Scenario: Pregunta dentro del presupuesto
- **GIVEN** `auto`, el remoto disponible, el local disponible y una pregunta cuya estimación más el máximo de salida no supera el presupuesto configurado
- **WHEN** se envía en modo abierto
- **THEN** el primer proveedor intentado es el local y la traza registra el motivo `presupuesto_local`

#### Scenario: Pregunta que supera el presupuesto
- **GIVEN** `auto`, el remoto disponible y una pregunta cuya estimación supera el presupuesto configurado
- **WHEN** se envía en modo abierto
- **THEN** el primer proveedor intentado es el remoto, el local no se llama y la traza registra el motivo `presupuesto_excedido` con las cifras estimadas

#### Scenario: Presupuesto sin configurar
- **GIVEN** `auto` sin `ATENEA_LOCAL_PRESUPUESTO_TOKENS`
- **WHEN** se envía una pregunta en modo abierto
- **THEN** el primer proveedor intentado es el local y la traza registra que el presupuesto no está configurado

### Requirement: auto con presupuesto excedido y sin remoto
En `auto` y modo abierto, si la estimación supera `ATENEA_LOCAL_PRESUPUESTO_TOKENS` y el remoto no está disponible (deshabilitado, sin configurar o bloqueado), el router SHALL intentar el local y registrar el motivo `presupuesto_excedido_sin_remoto`. En ningún caso SHALL llamarse al local después de haber llamado al remoto.

#### Scenario: Presupuesto excedido sin remoto disponible
- **GIVEN** `auto`, el remoto deshabilitado o sin configurar, el local disponible y una pregunta cuya estimación supera el presupuesto configurado
- **WHEN** se envía en modo abierto
- **THEN** se intenta el local, la traza registra el motivo `presupuesto_excedido_sin_remoto` y no se hace ninguna petición al remoto

### Requirement: auto pasa al remoto por señales medibles del local
En `auto`, una salida local SHALL rechazarse y la consulta SHALL ir al remoto si muestra alguna de estas señales (heurísticas, no una garantía):
- vacía;
- truncada;
- repetitiva;
- más larga que el máximo;
- con una referencia a documento;
- con un dato institucional no soportado;
- sin relación léxica con la pregunta.

La señal SHALL quedar en la traza.

#### Scenario: Salida local truncada
- **GIVEN** `auto`, un local simulado que devuelve texto con `finish_reason="length"` y el remoto disponible contra un servidor falso que responde 200
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la respuesta tiene `proveedor="remoto"` y la traza registra la inferencia local con `motivo="local_rechazado:truncada"`

#### Scenario: Salida local con un dato institucional
- **GIVEN** `auto`, un local simulado que responde «El Instituto Universitario Horizonte abre de 7:00 a 19:00» y el remoto disponible
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la salida local se rechaza con `motivo="local_rechazado:dato_institucional"` y la consulta va al remoto

#### Scenario: Salida local válida
- **GIVEN** `auto` y un local simulado que responde «La fotosíntesis convierte luz en energía química.» a «¿Qué es la fotosíntesis?»
- **WHEN** se envía la pregunta en modo abierto
- **THEN** la respuesta tiene `proveedor="local"` y el servidor falso del remoto no recibe ninguna petición

### Requirement: auto valida la respuesta remota y no vuelve al local
En `auto`, una salida remota SHALL validarse con las mismas señales antes de aceptarla. Si el remoto falla o su salida se rechaza, el sistema SHALL devolver una respuesta local válida ya obtenida en esa consulta si existe y, si no, el mensaje controlado. El local SHALL NOT llamarse después del remoto.

#### Scenario: Remoto falla tras un local rechazado
- **GIVEN** `auto`, un local simulado que devuelve texto vacío y un servidor falso que responde 500
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la respuesta es el mensaje controlado y la traza registra una inferencia local rechazada y una remota con `error_codigo="remoto_error"`

#### Scenario: Remoto con una cita inventada
- **GIVEN** `auto`, un presupuesto excedido y un servidor falso que responde «Según [D03], el plazo es de 30 días»
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la salida remota se rechaza, el local no se llama y la respuesta es el mensaje controlado

#### Scenario: Remoto no disponible en auto
- **GIVEN** `auto` con el remoto deshabilitado y un local simulado que devuelve texto vacío
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la respuesta es el mensaje controlado y no se hace ninguna petición al remoto

### Requirement: Decisión del router observable
Cada consulta del modo abierto que llegue a generación SHALL dejar en la traza:
- un paso `router` con el modo del router, la estimación de tokens, el presupuesto y el orden elegido;
- una fila en `inferencias` por cada intento, con `proveedor`, `modelo`, `motivo` y `error_codigo`.

#### Scenario: Traza de una decisión en auto
- **GIVEN** `auto` y una consulta que pasó del local al remoto
- **WHEN** se consulta `GET /trace/{id}`
- **THEN** existe un paso `router` con la estimación y el presupuesto, y dos inferencias en orden (local rechazada y remota aceptada)

### Requirement: Un intento, timeout y bloqueo por autenticación
Cada consulta SHALL hacer como máximo un intento al remoto, limitado por `ATENEA_REMOTE_TIMEOUT_S`. Los errores SHALL reducirse a códigos: 401 o 403 → `remoto_auth`, 429 → `remoto_limite`, 5xx → `remoto_error`, timeout → `remoto_timeout`. Tras `remoto_auth`, el remoto SHALL quedar bloqueado hasta reiniciar el proceso.

#### Scenario: 401 bloquea el remoto
- **GIVEN** `remote_only` y un servidor falso que responde 401
- **WHEN** se envían dos preguntas seguidas en modo abierto
- **THEN** el servidor falso recibe exactamente una petición y `GET /health` muestra `remoto.estado="error"` y `remoto.ultimo_error="remoto_auth"`

#### Scenario: Timeout del remoto
- **GIVEN** `remote_only` y un servidor falso que tarda más que `ATENEA_REMOTE_TIMEOUT_S`
- **WHEN** se envía una pregunta en modo abierto
- **THEN** la inferencia remota se registra con `error_codigo="remoto_timeout"` y el servidor falso recibió una sola petición

### Requirement: Estado del remoto sin secretos
`GET /health` SHALL exponer en `proveedores.remoto` exactamente:
- `estado`: `ok`, `no_configurado`, `deshabilitado` o `error`;
- `configurado`, `habilitado`, `modelo` y `ultimo_error`.

SHALL NOT exponer la clave, la URL base, la sesión ni el texto de errores del proveedor.

#### Scenario: Remoto sin clave
- **GIVEN** `auto`, `ATENEA_REMOTE_ENABLED=true` y `ATENEA_REMOTE_API_KEY` vacía
- **WHEN** se consulta `GET /health`
- **THEN** `remoto.estado="no_configurado"`, `remoto.configurado=false` y la respuesta no contiene ninguna URL

### Requirement: Enmascaramiento antes del envío remoto
Antes de construir el cuerpo de la petición remota, el sistema SHALL sustituir:
- correos por `[correo]`;
- teléfonos por `[telefono]`;
- números de documento por `[documento]`;
- direcciones por `[direccion]`;
- nombres propios detectables por `[nombre]`.

Es mejor esfuerzo: SHALL NOT bloquear el remoto por datos personales ni prometer anonimato absoluto.

#### Scenario: Pregunta con datos personales ficticios
- **GIVEN** `remote_only`, un servidor falso y la pregunta ficticia «Soy Ana Prueba, cédula 1012345678, vivo en Calle 10 # 20-30, mi correo es ana@ejemplo.test y mi número es 300 555 0199; ¿qué es la fotosíntesis?»
- **WHEN** se envía en modo abierto
- **THEN** el cuerpo recibido contiene `[correo]`, `[telefono]`, `[documento]` y `[direccion]`, y no contiene `ana@ejemplo.test`, `300 555 0199`, `1012345678` ni `Calle 10 # 20-30`

#### Scenario: La traza tampoco guarda el dato original
- **GIVEN** la misma pregunta ficticia
- **WHEN** se consulta `GET /trace/{id}` y se leen los bytes del archivo SQLite
- **THEN** ninguno contiene `ana@ejemplo.test`, `300 555 0199`, `1012345678` ni `Calle 10 # 20-30`

#### Scenario: Nombre propio no detectado
- **GIVEN** una pregunta con un nombre propio que el detector no reconoce
- **WHEN** se envía en modo abierto con el remoto
- **THEN** la petición se envía igual, con los demás datos enmascarados, y la documentación declara que el enmascaramiento de nombres es de mejor esfuerzo

### Requirement: La clave nunca sale del proceso
`ATENEA_REMOTE_API_KEY` SHALL usarse solo en la cabecera `Authorization` de la petición remota. SHALL NOT aparecer en:
- la representación de la configuración;
- SQLite y logs;
- `/health` y `/trace`;
- cuerpos de error HTTP;
- el frontend.

Los tests SHALL usar solo claves ficticias generadas en la prueba.

#### Scenario: Búsqueda de la clave de prueba
- **GIVEN** una clave de prueba aleatoria y un servidor falso, tras respuestas 200 y 401 y errores 400, 404 y 422
- **WHEN** se buscan los bytes de la clave en `/health`, `/trace`, las respuestas, los logs capturados, el archivo SQLite y su WAL
- **THEN** la clave no aparece en ninguno

### Requirement: Prueba real obligatoria del remoto
El remoto SHALL considerarse «no verificado» hasta que `docs\evidencias\` registre una llamada real desde la aplicación a OpenCode Go con una pregunta corta. El registro SHALL incluir fecha, HTTP, latencia, `proveedor` y `modelo`, y SHALL NOT incluir la clave, la sesión ni la URL con credenciales.

#### Scenario: Sin registro de la prueba real
- **GIVEN** que `docs\evidencias\` no contiene el registro de la llamada real
- **WHEN** se redacta la documentación o se prepara una demo
- **THEN** el remoto figura como «no verificado» y no se muestra como funcionalidad disponible

#### Scenario: Registro de la prueba real
- **GIVEN** la clave exportada solo en el entorno del proceso, `remote_only` y el remoto habilitado
- **WHEN** se ejecuta la prueba real con una pregunta corta
- **THEN** el archivo de evidencia contiene fecha, HTTP, latencia, `proveedor` y `modelo`, y una búsqueda booleana de la clave y de la sesión en ese archivo da falso

### Requirement: Sin proxy externo sin ADR
El router SHALL implementarse como cliente interno del backend. Incorporar LiteLLM, un proxy externo o una fachada compatible con OpenAI SHALL requerir antes un ADR que justifique costo, memoria (RAM y VRAM), dependencia y mantenimiento.

#### Scenario: Nueva dependencia de proxy sin ADR
- **GIVEN** un cambio que añade una dependencia de proxy a `backend\requirements.txt` sin ADR
- **WHEN** se revisa el cambio
- **THEN** el cambio se rechaza

### Requirement: Modo auto de la consulta usa el router para preguntas generales
Con `modo="auto"` en `POST /chat`, una pregunta general SHALL responderse con el router de modelos, como en modo abierto, y una institucional SHALL ir al RAG solo con el local. El remoto SHALL recibir solo el prompt de sistema general y la pregunta enmascarada, sin búsqueda web.

#### Scenario: Pregunta institucional en auto con el remoto habilitado
- **GIVEN** `auto` en el router, el remoto habilitado y el modo auto
- **WHEN** se envía «¿Cuánto tarda la emisión de un certificado de estudios?»
- **THEN** la respuesta lleva una cita de D09 y el remoto no recibe ninguna petición

### Requirement: Orden local y DeepSeek en auto
Con el router en `auto`, una salida local válida SHALL aceptarse sin llamar al remoto. DeepSeek (`deepseek-v4.1-flash`) SHALL usarse si se excede el presupuesto, si el local no está disponible o si su salida se rechaza. El local SHALL NOT llamarse después del remoto.

#### Scenario: Local válido en auto
- **GIVEN** `auto`, el remoto habilitado y un local que responde «La capital de Francia es París.»
- **WHEN** se envía «¿Cuál es la capital de Francia?» en modo auto
- **THEN** la respuesta tiene `proveedor="local"`, `desenlace="local_ok"` y `sin_evidencia=true`, y el remoto no recibe ninguna petición

#### Scenario: Local rechazado, DeepSeek responde
- **GIVEN** `auto` dentro del presupuesto, un local que no responde a la pregunta y un remoto válido
- **WHEN** se envía una pregunta general en modo auto
- **THEN** la respuesta tiene `proveedor="remoto"`, `desenlace="remoto_ok"` y `fallback=true`, y la traza tiene las inferencias `local` y `remoto`, en ese orden

#### Scenario: DeepSeek falla sin local válido
- **GIVEN** `auto`, un local que devuelve una salida vacía y un remoto que responde 500
- **WHEN** se envía una pregunta general en modo auto
- **THEN** la respuesta es el mensaje controlado con `motivo_proveedor="remoto_error"`, y el local se llamó una sola vez

### Requirement: Desenlace distinguible en la respuesta y la traza
Toda respuesta de `POST /chat` SHALL incluir `modo`, `desenlace`, `motivo_proveedor` y `fallback`, y la traza SHALL registrar un paso `desenlace` con los mismos valores. `desenlace` SHALL distinguir al menos `reglas`, `rag_cita`, `abstencion`, `limite`, `local_ok`, `local_rechazado`, `remoto_ok`, `remoto_error`, `remoto_rechazado` y `no_disponible`.

#### Scenario: Traza de un local rechazado
- **GIVEN** un local que respondió y se rechazó por `no_responde`
- **WHEN** se consulta `GET /trace/{id}`
- **THEN** el paso `desenlace` contiene `local_rechazado` y la inferencia local tiene `motivo="local_rechazado:no_responde"`

#### Scenario: Traza de un saludo
- **GIVEN** el mensaje «Holaaa»
- **WHEN** se consulta su traza
- **THEN** el paso `desenlace` contiene `reglas` y no hay recuperaciones ni inferencias
