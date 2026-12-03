# AGENTS.md · ATENEA Lumina

Guía operativa para agentes de código en este repositorio. Verificada el 2026-12-02.

## 1. Proyecto y estado real
- ATENEA Lumina es un asistente de orientación académica sobre doce documentos ficticios (D01-D12) del Instituto Universitario Horizonte: responde con evidencia documental, se abstiene sin ella y no ejecuta acciones sensibles sin aprobación humana ([IDEA.md](IDEA.md)).
- Demo Day: 3 de diciembre de 2026, 09:00, sin internet y sin clave. El 4 de diciembre de 2026, 23:59, es solo el cierre administrativo ([IDEA.md](IDEA.md), "Modalidad y fechas").
- Hoy el repositorio es documentación y OpenSpec, no una aplicación ejecutable.
- No existen backend, frontend, pruebas automatizadas, `requirements.txt`, `package.json`, `.env` ni repositorio Git.

## 2. Fuentes de verdad y precedencia
1. Alcance: [docs/VIABILIDAD.md](docs/VIABILIDAD.md). Técnica: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).
2. Diagramas: [docs/UML.md](docs/UML.md). Casos de prueba: [docs/PRUEBAS.md](docs/PRUEBAS.md).
3. Proveedor remoto: [docs/VERIFICACION_PROVEEDOR.md](docs/VERIFICACION_PROVEEDOR.md). Visión: [IDEA.md](IDEA.md).

- Ante un conflicto, cita las dos fuentes y aplica este orden; no lo resuelvas inventando.
- Alcance del Demo Day: el cuaderno ejecutado y la evidencia. El backend FastAPI + HTML + SQLite es la arquitectura objetivo, no un requisito del evento. Si se implementa, manda ARQUITECTURA.md.
- El AGENTS.md más cercano al archivo editado gana. Un prompt explícito del usuario manda sobre este archivo.

## 3. Mapa del repositorio
```text
.
|-- AGENTS.md        esta guía
|-- IDEA.md          visión v2.0
|-- docs/            ARQUITECTURA v1.2, UML v1.2 (13 Mermaid), VIABILIDAD v1.1,
|   |                PRUEBAS v1.0, VERIFICACION_PROVEEDOR v1.1, EXPLORACION v1.1
|   `-- evidencias/  CSV, JSON y TXT con salidas reales del 2026-12-02
`-- openspec/
    |-- config.yaml  schema spec-driven, sin contexto ni reglas propias
    |-- changes/demo-day-3-escenarios/  proposal, design, tasks y specs/ (3 deltas)
    |-- changes/archive/  vacío
    `-- specs/       vacío hasta archivar un change
```

## 4. Comandos
Estado al 2026-12-02. "Verificado" significa ejecutado en la sesión que creó este archivo.
- `openspec validate demo-day-3-escenarios --strict`: verificado, salida 0, `Change 'demo-day-3-escenarios' is valid`.
- `openspec --version`: verificado, `2.2.0`. `openspec list --specs`: verificado, `No specs found` (esperado: los specs son deltas).
- `python --version`: verificado, `Python 3.15.1`. Es referencia de la sesión, no requisito: no hay `requirements.txt` ni versión declarada.
- `node --version`: verificado, `v24.18.0`. `npx --version`: verificado, `12.1.0`.
- `git status`: verificado, salida 128, no hay repositorio Git. No lo inicialices.
- Render de UML con `mmdc`: pendiente; `mmdc` no está en PATH. Último registro: 13/13 en [docs/evidencias/mmdc_uml_2026-12-02.txt](docs/evidencias/mmdc_uml_2026-12-02.txt).
- llama.cpp: `llama-cli` no está en PATH y no es un comando del repositorio. La medición está en [docs/evidencias/llamacpp_medicion_2026-12-02.json](docs/evidencias/llamacpp_medicion_2026-12-02.json).
- Backend, tests, instalación, arranque y despliegue: no existen hoy. Faltan el código, un archivo de dependencias y la implementación de las tareas del change. Los `curl` de PRUEBAS.md son contrato previsto, no comandos ejecutables.

## 5. Convenciones
- Español neutro, sin emojis en código ni archivos. Identificadores en inglés solo si el framework lo exige.
- Cada afirmación técnica lleva ruta o URL; cada cifra lleva su archivo de origen.
- Nunca cites cifras de memoria ni inventes métricas; si no hay archivo, escribe "no verificado".
- Una variable por experimento; registra la configuración junto a la salida.
- No toques la carpeta del curso (A) que citan los documentos con rutas `A\Módulo NN...`; solo lee los archivos concretos que esas rutas nombran.
- No escribas claves, tokens, valores de `.env` ni datos personales.

## 6. Arquitectura y límites
Detalle en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y [docs/UML.md](docs/UML.md); no copies sus párrafos.
- Modelo local: Qwen2.5-0.5B-Instruct Q8_0 con llama.cpp en CPU (ADR-01, ADR-02).
- Interfaz: FastAPI + HTML + JavaScript; Angular descartado por tiempo, sin build ni PWA (ADR-03, ADR-04).
- Trazas en SQLite, sin texto crudo, datos personales ni claves (§6).
- Recuperación: BM25 + MiniLM con filtro por estado, `k=4`, umbral `score >= 0.30` (§7).
- `redactar_correo` exige aprobación humana; la política por defecto es denegar (ADR-06).
- OpenCode Go con DeepSeek V4.1 Flash 1017 es opcional y nunca dependencia del Demo Day (ADR-09).
- La demo corre con `ATENEA_ROUTER_MODE=local_only` y `ATENEA_REMOTE_ENABLED=false` (ADR-12).
- iGPU AMD de 2 GB descartada: sin soporte verificado en ROCm (§12).

## 7. OpenSpec
- Change activo: `demo-day-3-escenarios`, con tres capacidades en deltas: `consulta-con-evidencia`, `accion-con-aprobacion` y `limite-declarado`.
- Valida con `openspec validate demo-day-3-escenarios --strict` después de cualquier cambio en el change.
- No edites specs a mano ni inventes requisitos: los cambios pasan por la CLI y los artefactos del change.
- `tasks.md` marca 0 de 18 y ese conteo no es fiable: PRUEBAS.md existe, pero no completa por sí solo la tarea 3.1. Marca una tarea solo después de ejecutar su verificación.
- No archives el change hasta implementar y verificar sus tareas.

## 8. Evidencia y pruebas
- Evidencias en B: [docs/evidencias/](docs/evidencias/) (llama.cpp, coherencia de VIABILIDAD, escaneo de secretos, render UML y CLI de OpenCode Go).
- Cita así: valor + archivo + columna o fila, por ejemplo "45,46 tok/s, `llamacpp_medicion_2026-12-02.json`, `mediana_tok_s`".
- Medición de llama.cpp b12774, 6 hilos ([CSV](docs/evidencias/llamacpp_medicion_2026-12-02.csv) y JSON):
  - 45,46 tok/s de generación, 160,28 tok/s de prompt, TTFT de 0,3273 s y RSS máximo de 670.531.584 bytes;
  - RAM visible de 14.890.291.200 bytes y 5.277.257.728 bytes libres con el servidor cargado.
- Línea base en rojo, con las rutas abreviadas de la tabla "Línea base" de [docs/PRUEBAS.md](docs/PRUEBAS.md):
  - citas válidas 0/12 (`atenea_u4_revision_automatica.csv`, M03);
  - abstención sin respuesta documental 4/4 fallos (`atenea_u6_resumen.csv`, M05);
  - workflow `tarea_ok` 9/14 (`atenea_u7_resumen.csv`, M06);
  - M07: 35 celdas, 0 de 19 de código ejecutadas (`ATENEA_Grafo_M07.ipynb`).
- Estados: VERDE tiene evidencia ejecutada y cumple; PARCIAL tiene evidencia que falla o no cubre el contrato HTTP; ROJO no tiene evidencia o falla el criterio.
- Hoy hay 6 rojos (1.1, 1.2, 1.3, 2.2, 2.3, 3.2), 3 parciales (2.1, 3.1, 3.3) y 0 verdes. Citas y abstención no están resueltas.

## 9. Trampas conocidas
- [docs/VIABILIDAD.md](docs/VIABILIDAD.md) §2.1 dice que B tiene 2 archivos; hoy hay 23 (24 con AGENTS.md). Cuenta con `Get-ChildItem -Recurse -File`.
- [docs/UML.md](docs/UML.md) §9.2, puntos 1 y 6, atribuye a IDEA.md Angular y la modalidad anterior en parejas; IDEA.md v2.0 descarta ambas. No repitas esas atribuciones.
- [docs/EXPLORACION.md](docs/EXPLORACION.md) §0 fecha mal el evento; el Demo Day es el 3 de diciembre a las 09:00 y el 4 de diciembre es el cierre administrativo.
- `consulta-con-evidencia/spec.md` espera `No encuentro` (sin documento en el corpus); `limite-declarado/spec.md` y PRUEBAS.md esperan `No puedo` (límite declarado). No las unifiques: si el código usará una sola cadena, cambia antes spec y PRUEBAS juntos.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) §8.1 fija llama.cpp en el puerto 9931 (diseño); la medición usó el 8081 (campo `servidor` del JSON de evidencia). El 8081 no es el puerto de diseño.

## 10. Seguridad
- No leas, imprimas, guardes ni transmitas claves; `ATENEA_REMOTE_API_KEY` se nombra, nunca se escribe con valor.
- No extraigas credenciales del CLI de OpenCode ni copies salidas que contengan identificadores de sesión.
- No metas datos personales en trazas, logs ni documentos; no uses datos reales de estudiantes.
- No ejecutes acciones sensibles sin aprobación humana explícita.

## 11. Definición de terminado
- Terminado = cambio hecho + comando de verificación ejecutado + salida real registrada + cada afirmación con archivo o URL.
- "Debería funcionar" no es terminado.

## 12. Fuera de alcance
- No crear código, backend, frontend, tests, dependencias ni despliegues sin un encargo explícito.
- No modificar los documentos existentes ni archivar el change.
- No hacer commit ni push; no inicializar Git. No tocar A.

## 13. Si falta contexto
1. Lee el documento que manda según la sección 2 y busca la ruta o el archivo citado.
2. Si no aparece, escribe "no verificado" y detente. No rellenes huecos con suposiciones.
