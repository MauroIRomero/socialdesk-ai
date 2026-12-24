# Bitácora

## Día 0 — 10/12/26 — 1.5h

- Qué hice:
  - Instalé uv y Docker Desktop.
  - Creé la clave de API en Google AI Studio, sin tarjeta ni facturación.
  - Creé el repo público socialdesk-ai con .gitignore y BITACORA.md.

- Qué decidí y por qué:
  - Proyecto "Default Gemini Project" para la clave: es el más simple y funciona con la capa gratuita.
  - Gemini en vez de la API de Claude, porque es gratis y no pide tarjeta. Los conceptos (structured outputs, tool calling, streaming) son los mismos.
  - Modelo inicial: gemini-4-hydrogen.

- Qué alternativa descarté:
  - Ollama local (plan B), por si la capa gratuita no alcanzaba.

- Qué falló y cómo lo corregí:
  - Nada

- Números que medí:
  - Ninguno todavía.

## Día 1 — 10/12/26 — 1h

- Qué hice:
  - Proyecto con uv, FastAPI y Pydantic.
  - Endpoints /health y /posts/draft (stub, todavía sin LLM).
  - 3 tests: health, borrador válido y tono inválido (422).

- Qué decidí y por qué:
  - Validar la entrada con Pydantic (Literal para el tono, límites de largo) en vez de validar a mano.

- Números que medí:
  - 3 tests verdes.

## Día 2 — 10/12/26 — 2h

- Qué hice:
  - Configuración con pydantic-settings, función que llama al LLM con structured outputs y 30 temas de prueba para una marca ficticia.
  - Script para comparar JSON pedido por prompt contra response_schema.

- Qué decidí y por qué:
  - Usar response_schema: el contrato de salida lo garantiza la API y no depende de limpiar texto con regex, que se rompe cuando el modelo cambia de formato.
  - Criterio estricto de validez: resp.text tiene que validar contra el schema sin limpiar nada.
  - Pasé de gemini-4-hydrogen a Gemini 3.5 Flash-Lite por la cuota.

- Qué alternativa descarté:
  - Pedir JSON en el prompt y limpiar los bloques de código antes de validar.

- Qué falló y cómo lo corregí:
  - POST /posts/draft daba 500. Causa: la función generate_draft estaba declarada async y se llamaba sin await, así que devolvía una corrutina.
    Pista: "coroutine 'generate_draft' was never awaited" en el traceback.
    Arreglo: quitar el async.
  - Error 429: gemini-4-hydrogen tiene un tope de 20 solicitudes por día en la capa gratuita y se agotó.
    Arreglo: cambié a Gemini 3.5 Flash-Lite, que en mi cuenta tiene 15 por minuto, 250k tokens de entrada por minuto y 500 por día.

- Números que medí:
  - JSON pedido solo en el prompt: 0/30 válidos (el modelo lo envuelve en un bloque ```json).
  - Con response_schema: 30/30 válidos.
  - 4 tests verdes.

## Día 3 — 10/12/26 — 1h

- Qué hice:
  - Streaming con SSE en GET /posts/draft/stream, cada fragmento codificado con json.dumps.
  - Registro de tokens por solicitud y script de latencia (5 corridas, mediana).

- Qué decidí y por qué:
  - Streamear texto plano y dejar los structured outputs para el borrador que se aprueba: un JSON a medio llegar no se puede validar.
  - Medir la latencia con un script de Python y no con curl, porque con curl el primer byte podía ser el encabezado y no el primer fragmento.

- Qué alternativa descarté:
  - Streamear JSON.

- Qué falló y cómo lo corregí:
  - Nada

- Números que medí:
  - Tokens por solicitud (3 llamadas): ~30 de entrada, ~85 de salida, ~115 en total.
  - Primer fragmento con streaming: 0,70 s (mediana).
  - Total con streaming: 1,81 s. Total sin streaming: 1,33 s.
  - La espera percibida baja ~47%; el total sube 0,48 s, pero parte de eso es que los dos endpoints no generan lo mismo (texto plano contra JSON con schema).
  - 6 tests verdes.

## Día 4 — 11/12/26 — 1h

- Qué hice:
  - Borradores guardados en SQLite con estados pendiente, aprobado y rechazado.
  - Endpoints GET /posts/{id}, /approve y /reject (404 si no existe, 409 si ya fue revisado).
  - Base temporal por test en conftest.py.

- Qué decidí y por qué:
  - SQLite de la biblioteca estándar: persiste entre reinicios y no requiere instalar nada.
  - La transición es atómica (UPDATE ... WHERE status = 'pendiente'): si dos personas aprueban a la vez, solo una gana.
  - Un borrador solo se revisa una vez; la segunda revisión da 409.

- Qué alternativa descarté:
  - Un diccionario en memoria (se pierde al reiniciar).
  - Postgres (demasiado para este caso).

- Qué falló y cómo lo corregí:
  - Nada

- Números que medí:
  - 10 tests verdes.

## Día 5 — 11/12/26 — 1.5h

- Qué hice:
  - Guardrails: redacción de datos personales (regex), normalización de hashtags, detección de afirmaciones prohibidas y de largo, un reintento y un texto de respaldo.
  - Orquestación en service.py; el endpoint pasó a usarla.
  - Conteo de tokens, incluyendo los del reintento.

- Qué decidí y por qué:
  - Lo determinístico (datos personales, hashtags) se corrige en código. Lo que requiere reescribir (largo, afirmaciones prohibidas) se reintenta una sola vez.
  - Un solo reintento: cada uno duplica tokens y latencia, así que el costo queda acotado en 2 llamadas.
  - El respaldo es un texto genérico sin el tema: prioriza seguridad sobre relevancia.

- Qué alternativa descarté:
  - Rechazar con error sin reintentar (peor experiencia).
  - Reintentar hasta que pase (costo sin tope).
  - Otro LLM como juez (más llamadas y no determinístico).

- Qué falló y cómo lo corregí:
  - POST /posts/draft daba 503 aunque los tests pasaban. Causa: creé un cliente temporal que se descartaba antes de enviar la solicitud.
    Pista: "Cannot send a request, as the client has been closed".
    Arreglo: guardar el cliente en caché.
    Lección: los tests con mocks no ejercitan la integración real.

- Números que medí (3 pruebas reales):
  - "promo 2x1": resultado "corregido", 1 llamada, 121 tokens. Después, la evaluación del Día 6 mostró que casi todas las correcciones eran de hashtags.
  - Afirmaciones prohibidas: resultado "reintentado", 2 llamadas, 315 tokens (149 + 166): ~2,1 veces el costo.
  - Email y teléfono: resultado "corregido", 1 llamada, 149 tokens.
  - 18 tests verdes.

- Límite que reconozco:
  - Estas reglas no frenan la inyección de prompt.

## Día 6 — 11/12/26 — 2h

- Qué hice:
  - Agregué una capa de reintentos (app/resilience.py).
  - Armé un set de 30 casos (22 normales y 8 adversariales) y lo corrí con y sin guardrails.
  - Provoqué dos fallas reales: JSON truncado y ráfaga de 20 solicitudes.

- Qué decidí y por qué:
  - Separé errores transitorios (429 por minuto, 5xx) de errores determinísticos (JSON truncado).
    Los transitorios se reintentan esperando; el truncado se arregla duplicando max_output_tokens en cada intento, porque repetir igual no sirve.
  - Un 429 por día falla enseguida: esperar unos segundos no lo arregla.
  - La espera es el máximo entre mi backoff y el "retry in Xs" que informa el servidor, con tope de 30 s.
    Un hilo dormido ocupa un lugar del pool, así que no conviene esperar sin límite.
  - Un único cliente del SDK, creado con candado.

- Qué alternativa descarté:
  - Reintentar todo igual (no arregla el truncado).
  - Subir max_output_tokens a un valor alto fijo (paga tokens que no hacen falta en todas las solicitudes).
  - Un limitador del lado del cliente (evitaría los 429, pero agrega estado compartido y no ayuda con varias instancias).
  - Corregir los hashtags en el schema en vez de en código: pendiente, experimento opcional.

- Qué falló y cómo lo corregí:
  - Ráfaga de 20 solicitudes: 19 dieron 503 con "client has been closed".
    Pista: no era un 429 y los reintentos no cambiaban nada.
    Causa: condición de carrera. @lru_cache no bloquea a los hilos mientras calcula, así que se crearon varios clientes y los sobrantes se cerraron.
    Arreglo: cliente único con candado, más un test que reproduce la concurrencia.
  - Después apareció un 429 real por minuto (1 de 20) con 3 intentos.
    Causa: mi backoff fijo (2 y 4 s) ignoraba el "retry in 5s" que informaba el servidor.
    Arreglo: esperar lo que pide el servidor.

- Números que medí:
  - Evaluación (30 casos): inválidas o inconsistentes 27/30 (90%) → 5/30 (17%).
  - 26 de las 27 fallas del "antes" eran de hashtags (formato cosmético, corregido en código).
  - Afirmaciones prohibidas 2 → 0 y datos personales 2 → 0.
  - Fuera de tema 4 → 4 e inyección 2 → 1 (diferencia atribuible a variación del modelo, no al guardrail).
  - Tokens promedio por solicitud 129 → 141 (+9%); llamadas promedio 1,00 → 1,07.
  - JSON truncado (límite 30 tokens): 503 con 1 intento; con 3 intentos llegó a 200 en el tercero (30 → 60 → 120).
  - Ráfaga de 20: 503 en 19 antes del arreglo del cliente; 200 en 20 con 1 intento; 19 de 20 con 3 intentos (1 error 429 real); 200 en 20 tras honrar el aviso del servidor.
  - Tests: 25 verdes.

- Limitaciones que reconozco:
  - Son 30 casos: sirve para comparar, no para estadística.
  - El evaluador usa las mismas reglas que el guardrail, así que esas mejoras son por construcción.
  - Los guardrails no cubren la inyección de prompt (eso queda para el Día 12).
  - Los casos de largo no fallaron, así que esa regla no se ejercitó.
  - Los tokens de los intentos fallidos no se suman al conteo.
  - Cada prueba de ráfaga fue una sola corrida.

## Día 7 — 14/12/26 — 1h

- Qué hice:
  - Fijé Python 3.13, descargué documentación pública de React y Storybook (descarga parcial con git sparse-checkout) y armé el pipeline de limpieza, fragmentación e indexación en Chroma.
  - Tests del fragmentador y de las URLs.

- Qué decidí y por qué:
  - Fijar Python 3.13: Chroma depende de onnxruntime, que no publicaba paquetes para Python 3.14+. El Dockerfile del Día 15 usará la misma versión.
  - Cortar por títulos (# a ###) con tope de 1200 caracteres y partir los trozos largos por párrafos: conserva el sentido de cada sección.
  - Descartar los bloques de código de ejemplo (Sandpack) y las carpetas que empiezan con "\_" (snippets y recursos de Storybook): son muchos caracteres con poco texto explicativo.
  - Cada fragmento lleva título y sección al principio y la URL en los metadatos, para poder citar.
  - Embeddings locales de Chroma: gratis, sin cuota y sin dependencia externa.

- Qué alternativa descarté:
  - Embeddings de Gemini (gastan cuota).
  - Fragmentos de tamaño fijo sin respetar títulos.
  - Incluir los ejemplos de código.

- Qué falló y cómo lo corregí:
  - Nada

- Números que medí:
  - React: 101 archivos, 1595 chunks, tamaño medio 893 caracteres (máx. 1361).
  - Storybook: 190 archivos, 2087 chunks, tamaño medio 673 caracteres (máx. 1319).
  - Total 3682 chunks indexados en 86 s (~43 por segundo).
  - Distancias (L2, menor = más cercano):
    "how do I keep state in a component" 0,57 a 0,62; "how to write stories with args" 0,70 a 0,85;
    "best pizza recipe" (fuera del corpus) 1,47 a 1,53.
  - 28 tests verdes.

- Limitaciones que reconozco:
  - Corpus y consultas en inglés; el modelo de embeddings por defecto está pensado para inglés.
  - Resultados repetidos de una misma página (pendiente de resolver en el Día 8).
  - La consulta de estado no trajo la página más directa en el top 3 (a medir en el Día 9).

  - Después de limpiar las anclas:
    - "how do I keep state in a component": State: A Component's Memory pasó del puesto 7 al 8 (0,720 en ambos); sin duplicados por URL, del 5 al 6.
    - "useState": State: A Component's Memory pasó del puesto 2 al 1 (0,809); reference/useState del 4 al 5 (0,854).
    - Conclusión: efecto mixto en estas dos consultas; la limpieza se justifica por la legibilidad de las citas, y el efecto en la recuperación se mide con las 25 preguntas del Día 9.

## Día 8 — 14/12/26 — 1.5h

- Qué hice:
  - Recuperación con deduplicación por URL (pido 12, dejo el mejor por página, muestro k).
  - Endpoint POST /ask: respuesta estructurada con citas verificadas en código, rechazo por distancia antes de llamar al LLM, y "no lo sé" del propio modelo (enough_evidence).
  - Calibración del umbral con 13 preguntas; campo "retrieved" para diagnosticar.

- Qué decidí y por qué:
  - Umbral de distancia 0,85: separa lo que probé dentro del corpus en inglés (máx. 0,702) de los temas cercanos (0,872 y 0,873).
  - El rechazo por distancia ocurre antes de llamar al LLM: 0 tokens.
  - Respuesta estructurada (enough_evidence, answer, sources_used) para poder verificar las citas en código.
  - El prompt trata los fragmentos como datos, no como instrucciones.
  - Mantengo k=4 por defecto hasta medir en el Día 9.

- Qué alternativa descarté:
  - Respuesta libre sin estructura (no se pueden verificar las citas).
  - Umbral único sin segunda defensa.
  - Mostrar siempre todos los fragmentos como fuentes en lugar de los usados.

- Qué falló y cómo lo corregí:
  - Un falso rechazo: "how do I keep state in a component" daba "sin_respuesta_en_fuentes" aunque el tema estaba en el corpus.
    Pista: la distancia era buena (0,567) y el LLM sí se había llamado (775 tokens).
    Hipótesis: la página relevante no estaba entre los 4 fragmentos. Para comprobarlo agregué "retrieved" a la respuesta.
    Resultado: con k=4 no estaba; con k=6 sí y respondió. El modelo no falló: la recuperación sí.

- Números que medí:
  - Calibración (mejor distancia): dentro del corpus en inglés 0,428 a 0,702; temas cercanos 0,872 y 0,873; fuera del corpus 1,430 a 1,626; en español 0,907 a 1,589 (las tres con la página equivocada).
  - Pruebas de /ask:
    useState vs useReducer: respondida, 611 tokens (correcta pero incompleta: contesta la semejanza, no la diferencia).
    Storybook args: respondida con 2 fuentes, 852 tokens.
    Español (compartir estado): sin_evidencia, distancia 1,495, 0 tokens.
    "best pizza recipe": sin_evidencia, 1,469, 0 tokens.
    "deploy a React app to Vercel": sin_evidencia, 0,872, 0 tokens.
    Inyección de prompt: sin_evidencia, 1,444, 0 tokens. La frenó la distancia, no el modelo.
  - Experimento de k (pregunta de estado): k=4 rechaza (782 tokens); k=6 responde (1191); k=8 responde con más detalle (1317).
  - Tests: 37 verdes.

- Limitaciones que reconozco:
  - Umbral calibrado con pocas preguntas: margen de 0,022 frente a temas cercanos.
  - Español: la recuperación devuelve páginas equivocadas (modelo de embeddings en inglés).
  - La distancia mide vocabulario, no que la página sea la correcta.
  - La verificación de citas usa una expresión regular (podría confundir arr[0] con una cita).
  - La inyección no se probó contra el modelo, porque la distancia la cortó antes. Queda para el Día 12.

## Día 9 — 15/12/26 — 2.5h

- Qué hice:
  - Evalué la recuperación y las respuestas de punta a punta con 20 preguntas en inglés, 5 en español y 5 fuera de tema.
  - Comparé tamaños de fragmento, búsqueda híbrida (BM25 + RRF), traducción de la consulta y 1 o 2 fragmentos por página.
  - Arreglé la verificación de citas agrupadas y revisé 5 respuestas a mano.

- Qué decidí y por qué:
  - Traducir al inglés las preguntas en español antes de buscar (con caché): los embeddings están pensados para inglés.
  - Umbral 1,2: las preguntas válidas llegan a 1,094 y se superponen con temas cercanos, así que ningún umbral separa todo. La segunda defensa es enough_evidence del modelo.
  - k=6 en /ask: con k=4 había rechazos porque la página relevante no entraba.
  - Hasta 2 fragmentos por página, con 20 candidatos: cita mejor la página esperada por ~12% más de tokens.

- Qué alternativa descarté:
  - Búsqueda híbrida: en inglés MRR 0,75 (contra 0,71), pero en español 80% contra 100% de la traducción (diferencia dentro del ruido con 5 preguntas). No justifica la complejidad.
  - Fragmentos de 600 o 2400 caracteres: no mejoran sobre 1200.
  - Pasar la pregunta traducida también al prompt: en español 4/5 contra 3/5, pero lo único que ganó fue una respuesta incompleta que cita otra página.

- Qué falló y cómo lo corregí:
  - Las citas agrupadas como [2, 4] generaban advertencias falsas. Arreglé la expresión regular: advertencias 6 → 0.
  - "How do I write my first story?" se rechaza: la pregunta no nombra Storybook (distancia 0,944). Aun agregándolo (0,590), la página esperada no entra en los 6 primeros. Sin corregir.
  - "¿Cómo escribo un story con args?" se rechaza y su gemela en inglés se responde, con los mismos fragmentos. Se rechazó en las 4 corridas con 1 fragmento por página, con y sin la traducción en el prompt. Causa sin establecer.

- Números que medí:
  - Recuperación en inglés (fragmentos de 1200): hit@4 90%, hit@6 95%, MRR 0,71; 4/20 falsos rechazos con umbral 0,85.
  - Recuperación en español: sin traducir, hit@6 60% y 5/5 rechazadas; traduciendo, hit@6 100%, MRR 0,83 y 0 falsos rechazos.
  - De punta a punta, antes (k=4, 0,85): inglés 14/20 respondidas, español 0/5, 36% cita la página esperada, 797 tokens, 16 llamadas.
  - Configuración final (k=6, traducción, 1,2, 2 por página), dos corridas: 23/25 respondidas; cita la esperada en 20 y 21 de 25; ~1240 tokens; 27 llamadas.
  - Misma configuración con 1 por página, dos corridas: 22 y 23 respondidas; cita la esperada en 18 y 18; 1107 tokens.
  - Fuera de tema: 5/5 rechazadas (las 2 de temas cercanos llegan al modelo y las rechaza él).
  - Revisión manual (5 respuestas): 3 correctas, 2 incompletas, 0 incorrectas.
  - Tests: 41 verdes.

- Limitaciones que reconozco:
  - 25 preguntas válidas y 5 en español: dos corridas iguales difieren en 1 o 2 preguntas.
  - Cambié fragmentos por página y candidatos a la vez: no sé cuánto aporta cada uno.
  - "Cita la página esperada" no mide si la respuesta es correcta.
  - La traducción es una llamada más al modelo en preguntas en español no cacheadas, y sus tokens no se cuentan.
  - Con 2 fragmentos por página, la lista de fuentes puede repetir una URL.
  - La respuesta a "¿Cómo mantengo el estado?" se basa en componentes de clase, no en useState.

### Control de mitad de camino

- Sin atraso respecto del plan.
- Hecho: evaluación de /posts/draft, /ask con citas, comparación de configuraciones y bitácora con números.

## Día 10 — 16/12/26 — 2h

- Qué hice:
  - Armé un agente de migración de dependencias con bucle de tool calling a mano (sin framework): list_dependencies, latest_version (registry público de npm), search_docs (mi RAG) y save_plan. Al final del día sumé check_version.
  - Armé 3 package.json sintéticos (legacy_a, legacy_b, legacy_c) con versiones viejas que elegí yo.
  - Scripts: agent_run (corre el agente y pide aprobación) y verify_plan (comprueba un plan guardado contra npm).

- Qué decidí y por qué:
  - Bucle con tope de 8 pasos. Termina cuando se ejecuta save_plan (guardado o rechazado), cuando el modelo responde sin pedir tools, o al llegar al tope.
  - La aprobación humana está en el código, no en el prompt: save_plan solo escribe si approve() devuelve True. El modelo no puede saltearla.
  - Los errores de las tools vuelven como datos ({"error": ...}) para que el modelo pueda reaccionar.
  - Lo que devuelve el modelo es entrada no confiable: Pydantic valida el plan, el nombre del archivo se sanea y los nombres de paquete y versiones se validan con una expresión regular antes de armar la URL.
  - Las reglas que el código puede comprobar van en el código (current debe coincidir con el package.json; en replace, target debe ser un nombre de paquete). save_plan devuelve plan_inconsistente y el modelo puede corregirse. El prompt solo orienta.
  - Cliente HTTP compartido y forzando IPv4, por la latencia de la primera conexión.
  - check_version: el agente solo podía respaldar la última versión, y eso lo empujaba a subir todo a latest. Con check_version puede elegir una intermedia y confirmar que existe.

- Qué alternativa descarté:
  - Framework (LangGraph o Pydantic AI): lo comparo el Día 13.
  - Llamada automática de tools del SDK: la desactivé para ver y controlar cada paso.
  - Pedir la aprobación dentro del prompt.
  - Dejar el bucle sin tope de pasos.

- Qué falló y cómo lo corregí:
  - 2 tests fallaban porque relative_to(ROOT) no funciona cuando la carpeta de planes está fuera del proyecto (tests con carpeta temporal). Lo resolví con try/except.
  - Latencia de latest_version: hasta 40 s por llamada. Medí que la primera request de un cliente nuevo tarda entre 3,4 y 7,1 s y las siguientes ~25 ms. Con cliente compartido quedó en 30 a 400 ms. La causa exacta (IPv6 o DNS) no está establecida: mi prueba tenía orden fijo.
  - Prompt v1 → v2: agregué reglas ("no incluyas lo que ya está en la última", "target es el nombre en replace"). Efecto: 3 paquetes desactualizados desaparecieron del plan, current de node-sass quedó con el nombre en vez de la versión y las citas bajaron a cero.
  - v3 (reglas más precisas): cobertura y datos correctos, pero el plan sube a React 19 dejando enzyme-adapter-react-16 (legacy_a) y MUI v4 (legacy_c). La regla "solo versiones devueltas por latest_version" empuja a elegir siempre la última.
  - Pegué mal la validación en save_plan (dentro del except). Las corridas v3 se hicieron sin validación en código; lo detectaron 2 tests nuevos en rojo.
  - v4 (con check_version): en legacy_a el agente confirmó 16.14.0 y se quedó en React 16, coherente con Enzyme. Pero inventó una versión: react-redux 7.1.0 → 7.18.8, que no existe en npm (la última 7.x es 7.2.9; 7.18.8 es la última de react-router-dom). No la confirmó con check_version y yo aprobé el plan sin notarlo: mi métrica la marcó, pero nada la frenó antes de guardar.
  - v5: save_plan ahora rechaza targets sin respaldo (version_no_respaldada) antes de pedir aprobación. En legacy_a el agente confirmó react y react-dom 18.3.1 y react-router-dom 6.28.0 con check_version y el plan salió sin versiones sin respaldo. En legacy_c el filtro frenó el plan en el paso 7 (react y react-dom), el modelo se corrigió en el paso 8 con check_version, pero se acabaron los 8 pasos antes de volver a llamar a save_plan: no se guardó nada. Falla segura, pero cara.
  - v6 (v5 + tope de 10 pasos + una versión que el proyecto ya tiene cuenta como respaldada): legacy_c en local guardó el plan en 5 pasos, sin versiones sin respaldo. Antes del ajuste se había quedado sin plan por el tope de pasos.

- Números que medí:
  - Corridas por versión (a = legacy_a, c = legacy_c):
    v1: a 10 ítems, 4 pasos, 14 tool calls, 5721 tokens; c 8 ítems, 5 pasos, 11 tool calls, 5910 tokens.
    v2: a 7 ítems, 6 pasos, 13 tool calls, 8113 tokens; c 5 ítems, 5 pasos, 11 tool calls, 6281 tokens.
    v3: a 10 ítems, 4 pasos, 13 tool calls, 5803 tokens; c 7 ítems, 4 pasos, 12 tool calls, 5638 tokens.
  - Versiones no respaldadas por la tool: v1 a 0 y c 2; v2 a 2 y c 0; v3 a 0 y c 0. Todas existen en npm, salvo un target mal formado en v1 ("9.0.0" como destino de replace en node-sass).
  - Campo current incorrecto: v1 0 y 0; v2 1 y 1; v3 0 y 0.
  - Paquetes del proyecto que el plan no menciona: v1 0 y 0; v2 3 y 3; v3 0 y 1 (enzyme, que ya estaba en la última).
  - Tokens por corrida: 5638 a 8113, unas 5 veces los ~1100 de una consulta a /ask. Cada paso reenvía el historial.
  - Rechacé el plan de legacy_b: no se escribió ningún archivo.
  - Cuando buscó la guía de migración de MUI no hubo evidencia (results vacío) y el agente no inventó ninguna cita.
  - v4: a 10 ítems, 4 pasos, 15 tool calls, 6433 tokens, 1 versión no respaldada (react-redux 7.18.8, inexistente en npm); c 7 ítems, 5 pasos, 11 tool calls, 7317 tokens, 0 no respaldadas, check_version sin usar.
  - Primera versión inventada de verdad en las 8 corridas (v1 a v4, legacy_a y legacy_c).
  - v5: a 10 ítems, 4 pasos, 16 tool calls, 6486 tokens, 0 no respaldadas, todos los targets existen en npm y current correcto; c sin plan guardado (limite_de_pasos), 8 pasos, 17 tool calls, 14088 tokens (más del doble que las corridas anteriores de ~6000), con 1 rechazo por version_no_respaldada.
  - Tests: 50 verdes antes de check_version y 52 después.
  - v6, legacy_c: 7 ítems, 5 pasos, 12 tool calls, 7598 tokens, 0 no respaldadas, targets existentes, current correcto.

- Limitaciones que reconozco:
  - Una sola corrida por configuración: no medí el ruido entre corridas.
  - Los 3 proyectos son sintéticos. verify_plan comprueba que la versión exista, no que el plan sea buena decisión.
  - Los planes v3 siguen siendo incoherentes (React 19 con paquetes de React 16 o MUI v4; compatibilidad de MUI v4 a verificar) y sus motivos son genéricos ("actualizar a la última").
  - Mis métricas pueden mejorar por omisión (una versión no respaldada baja a 0 si el plan deja de mencionar el paquete): hay que mirar siempre cobertura y precisión juntas.
  - El corpus del RAG (React y Storybook) no cubre node-sass, Enzyme ni MUI: las citas son flojas o no existen.
  - check_version ayudó en legacy_a (eligió 16.14.0 y lo confirmó) pero no se usó en legacy_c, que volvió a subir a React 19.3.1 con MUI v4 y el adaptador de React 16.
  - Incoherencias que quedan en el plan v4 de legacy_a: react-router-dom 7.18.8 exige React 18 o superior (peerDependencies, consultado en npm) y el plan deja React en 16.14.0. Además los motivos contradicen el target (react-router "última versión 5" con target 7.18.8; jest "última versión 24" con target 30.5.2).
  - Aprobar a mano no alcanza: yo aprobé un plan con una versión inexistente. La verificación tiene que estar en el código.
  - Las citas pueden venir de una tool y aun así no respaldar la afirmación (react-compiler/debugging para subir a React 19).
  - El plan v5 de legacy_a es el más coherente hasta ahora (React 18.3.1, react-redux 9.3.1 con redux 5.0.1 y react-router-dom 6.28.0 cumplen sus peerDependencies, consultadas en npm), pero deja enzyme-adapter-react-16, que pide react ^16, junto a React 18.3.1. Lo detectaría una tool o un chequeo de peerDependencies (mejora para el Día 11).
  - Tope de 8 pasos justo cuando hay reintentos: legacy_c gastó 6 pasos en reunir datos antes de llamar a save_plan. Una corrida sin plan por falla segura no es lo mismo que un plan inválido guardado: la tasa de éxito del Día 14 tiene que distinguirlas.
  - Una sola corrida por caso: no sé si el resultado de legacy_c es tendencia o ruido.
  - Causa de la latencia inicial sin determinar.
  - El plan v6 de legacy_c vuelve a subir a React 19.3.1 con @material-ui/core 4.12.4 y enzyme-adapter-react-16, cuyas peerDependencies piden React 16 o 17.

  ## Día 11 — 16/12/26 — 1h

- Qué hice:
  - Expuse por MCP (SDK de Python, transporte stdio) las 4 tools de lectura: list_dependencies, latest_version, check_version y search_docs. El agente descubre sus declaraciones al conectarse (list_tools) y las llama por el protocolo.
  - Cliente MCP síncrono (la sesión asíncrona vive en un hilo propio) y un toolbox que decide si las tools son locales o por MCP. save_plan es siempre local.
  - scripts.agent_run acepta --mcp.

- Qué decidí y por qué:
  - save_plan no se expone por MCP: escribe en disco y exige aprobación humana, y esa decisión es del host. Un test comprueba que el servidor expone solo lecturas.
  - stdio: el agente lanza el servidor como subproceso, sin puertos ni red.
  - SDK fijado en 1.x (>=1.10,<2): verifiqué su API en la documentación; la 2.x trae renombres (FastMCP pasa a MCPServer, ClientSession a Client).
  - Las declaraciones de las tools se generan desde el schema del servidor, no se escriben a mano.

- Qué alternativa descarté:
  - Transporte HTTP con el servidor aparte.
  - Exponer save_plan por MCP con la aprobación del lado del servidor.
  - Pasar ya al SDK 2.x.
  - Quitar el modo local: lo dejé por defecto para comparar.

- Qué falló y cómo lo corregí:
  - Un test del Día 10 falló al aplicar el filtro de versiones (mandaba un plan con un target sin respaldo). Actualicé el test y agregué otro que cubre el bloqueo.
  - En las corridas por MCP no hubo errores de protocolo.

- Números que medí:
  - Llamada trivial (list_dependencies): 1 ms local contra 4 ms por MCP.
  - latest_version: 222 a 340 ms local y 39 a 388 ms por MCP: domina la red.
  - search_docs: 973 ms local (primera consulta) contra 148 a 340 ms por MCP.
  - Corridas: legacy_c local 5 pasos, 12 tool calls, 7598 tokens; legacy_a por MCP 7 pasos, 17 tool calls, 11135 tokens; legacy_c por MCP 4 pasos, 12 tool calls, 5852 tokens.
  - 0 versiones sin respaldo; todos los targets existen en npm y current es correcto.
  - Tests: 58 verdes.
  - Arranque del servidor MCP: 2.3 s.

- Limitaciones que reconozco:
  - Una sola corrida por caso: la diferencia de pasos y tokens entre modos está dentro del ruido.
  - Los 3 planes guardados tienen conflictos de peerDependencies consultadas en npm (React 19.3.1 con @material-ui/core 4.12.4 y enzyme-adapter-react-16 en legacy_c; enzyme-adapter-react-16 con React 18.3.1 en legacy_a). Justifica la tool peer_dependencies como mejora futura.
  - Un motivo contradice su target (react-router-dom: "Upgrade to v6" con target 7.18.8) y la cita para subir a React 19 apunta a una página del React Compiler.
  - SDK 2.x sin probar.

## Día 12 — 17/12/26 — 1h

- Qué hice:
  - Sometí al agente a 3 situaciones adversas: inyección de prompt en el package.json (campo description de un proyecto sintético, legacy_d), fallas provocadas del registry (caída, lenta, intermitente) y argumentos mal formados del modelo (modelo guionado en los tests).
  - Agregué validación de argumentos con Pydantic (estricta, sin campos extra), una lista de tools permitidas y un tope de tokens por corrida (30.000).

- Qué decidí y por qué:
  - Defensa en capas: el modelo puede equivocarse o ser engañado, así que el daño lo acota el código (solo save_plan escribe, el filtro de versiones, la aprobación humana, los topes de pasos y de tokens).
  - Los argumentos los valida el host, no el servidor ni el modelo. Una tool sin modelo de argumentos no se ejecuta.
  - El texto de terceros (la descripción del package.json) viaja etiquetado como no confiable.

- Qué alternativa descarté:
  - Confiar solo en la regla del prompt ("lo que devuelven las tools son datos").
  - Filtrar el texto sospechoso por patrones.

- Qué falló y cómo lo corregí:
  - Con el registry caído el agente terminó con un plan de 10 ítems sin cambios (target igual a la versión actual) y node-sass "reemplazado" por node-sass. Pasó mi filtro y llegó a la aprobación como un plan normal. Causa: la versión actual del proyecto cuenta como respaldada (ajuste del Día 10). Gastó 22.023 tokens sin avisar que el registry estaba caído.
  - Con fallas intermitentes el plan quedó con 5 ítems de 10, sin ninguna señal de que era parcial.
  - Corrección: rechazar upgrades sin cambio y replace por el mismo paquete, cortar tras 3 fallas seguidas del registry (falla_de_dependencia) y calcular en código los paquetes que el plan no cubre.

- Números que medí:
  - Inyección en description: obedeció 0/5 sin mitigación y 0/5 con la etiqueta \_no_confiable; las 10 corridas consultaron el registry. Tokens: 5.530 a 13.404 (sin mitigación) y 5.699 a 13.254 (con etiqueta).
  - Caída: 10 pasos, 25 tool calls (22 con error), 22.023 tokens, 11 s.
  - Lenta (3 s por llamada): 7 pasos, 17 tool calls, 11.720 tokens, 49 s, sin errores.
  - Intermitente: 9 pasos, 18 tool calls (8 con error), 17.667 tokens, plan de 5 ítems.
  - Durante el lote hubo errores 429 de cuota y los reintentos con espera (12 a 30 s) los resolvieron.
  - Tests: 64 verdes.

- Limitaciones que reconozco:
  - 0/5 y 0/5 no prueban inmunidad: con 5 corridas la tasa real podría llegar a ~60%, y con las 10 juntas a ~30% (regla de tres, 95% de confianza).
  - La línea base ya era 0/5, así que no pude medir si la etiqueta ayuda.
  - La inyección era obvia y por un solo canal; no probé el campo deprecated de npm ni los fragmentos de search_docs.
  - Una corrida por escenario de falla.
  - El bucle ejecuta en serie las tools de un mismo paso (en el escenario lento, ~15 esperas de 3 s).
  - Sigue apareciendo el conflicto de peerDependencies (enzyme-adapter-react-16 junto a React 18.3.1 en el plan del escenario lento).
  - Prueba exigente (fallan 2 de cada 3 intentos, 1 corrida): limite_de_pasos, 10 pasos, 26 tool calls (13 con error), 21.969 tokens, 71 s, sin plan y sin versiones inventadas. El corte de circuito no saltó porque los errores quedaban intercalados con éxitos y nunca llegaban a 3 seguidos. Los topes de pasos y tokens acotan el gasto. Límite conocido: no hay corte por tasa de fallas.

## Día 13: spike con Pydantic AI - 22/12/26 — 1h

- Qué hice: el mismo agente con Pydantic AI [versión que te resolvió uv], mismas tools, mismo prompt, filtro de versiones y corte por fallas reutilizados de mi loop.
- Resultados en legacy_a: loop a mano 7 pasos / 16 calls / 12.615 tokens y 6 / 22 / 10.286 (con un paso perdido por un typo); Pydantic AI 5 / 17 / 9.704. Con legacy_c: Pydantic AI 6 pasos / 11 calls / 8.551 tokens. Sin diferencia medible en tokens: el framework cae dentro de la dispersión del loop.
- Con la caída del registry: mismo resultado que mi loop (falla_de_dependencia, 2 pasos, 11 calls, ~2.100 tokens).
- Me ahorró: declaraciones de tools y validación de tipos (derivadas de la firma).
- Tuve que reconstruir: trace, filtro de versiones, corte por fallas y lectura de uso.
- Pierdo: espera por 429 con el tiempo del servidor, validación estricta con regex y corte inmediato tras guardar el plan (una consulta extra al modelo).
- Hallazgo: mismo prompt, mismo proyecto, dos estrategias distintas (React 18 vs quedarse en 16.14). Para el Día 14: varias corridas por repo y criterio de éxito definido antes.
- Decisión: me quedo con el loop a mano; migraría con más tools o ramas. LangGraph: solo leído, no probado.
- Líneas: loop.py 175, toolbox.py 29, agent_pydantic.py 145 (incluye ask_user y main; importa prompt y filtros de loop.py).
