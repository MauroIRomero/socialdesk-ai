# Bitácora

## Día 0 — 10/12/26 — 1.5h

- Qué hice:
  - Instalé uv y Docker ([completá: Docker Desktop u otra opción]).
  - Creé la clave de API en Google AI Studio, sin tarjeta ni facturación.
  - Creé el repo público socialdesk-ai con .gitignore y BITACORA.md.

- Qué decidí y por qué:
  - Proyecto "Default Gemini Project" para la clave: es el más simple y funciona con la capa gratuita.
  - Gemini en vez de la API de Claude, porque es gratis y no pide tarjeta. Los conceptos (structured outputs, tool calling, streaming) son los mismos.
  - Modelo inicial: gemini-4-hydrogen ([completá: por qué lo elegiste]).

- Qué alternativa descarté:
  - Ollama local (plan B), por si la capa gratuita no alcanzaba.
  - [completá: otra opción de Docker que hayas descartado, si la hubo]

- Qué falló y cómo lo corregí:
  - [completá: algo que haya fallado en la instalación, o "nada"]

- Números que medí:
  - Ninguno todavía.

## Día 1 — 10/12/26 — 1h

- Qué hice:
  - Proyecto con uv, FastAPI y Pydantic.
  - Endpoints /health y /posts/draft (stub, todavía sin LLM).
  - 3 tests: health, borrador válido y tono inválido (422).

- Qué decidí y por qué:
  - Validar la entrada con Pydantic (Literal para el tono, límites de largo) en vez de validar a mano.

- Qué alternativa descarté:
  - [completá: por ejemplo, Flask o Django, o validación manual]

- Qué falló y cómo lo corregí:
  - [completá, o "nada"]

- Diferencias que noté con Node/TypeScript:
  - [completá con tu observación]

- Números que medí:
  - 3 tests verdes.

## Día 2 — 10/12/26 — 2h

- Qué hice:
  - Configuración con pydantic-settings, función que llama al LLM con structured outputs y 30 temas de prueba para una marca ficticia.
  - Script para comparar JSON pedido por prompt contra response_schema.

- Qué decidí y por qué:
  - Usar response_schema: el contrato de salida lo garantiza la API y no depende de limpiar texto con regex, que se rompe cuando el modelo cambia de formato.
  - Criterio estricto de validez: resp.text tiene que validar contra el schema sin limpiar nada.
  - Pasé de gemini-4-hydrogen a Gemini 3.5 Flash-Lite por la cuota (ver abajo).

- Qué alternativa descarté:
  - Pedir JSON en el prompt y limpiar los bloques de código antes de validar.
  - [completá: si hiciste la comparación opcional, el porcentaje de esa variante]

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
  - [completá, o "nada"]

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
  - [completá, o "nada"]

- Números que medí:
  - 10 tests verdes.
  - El borrador sobrevive al reinicio del servidor: [completá: sí/no].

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
  - Licencias: React (CC-BY-4.0, según LICENSE-DOCS.md); Storybook: [completá].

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
- Pendiente: completar los campos [completá] de días anteriores.
