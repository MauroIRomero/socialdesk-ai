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
