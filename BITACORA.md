# Bitácora

## Día 0 — 10/12/26 — 1.5h

Instale todo lo necesario.
Google AI studio tiene como modelos gratis: Gemini 4 Hydrogen, Gemini 3.8 Flash, Gemini Decision 1

## Día 1 — 10/12/26 — 1h

Cree los primeros archivos python y tests

## Día 2 — 10/12/26 — 2h

Nombre del modelo elegido Gemini 3.5 flash lite. Gemini 4 Hydrogen tenia limite demasiado bajo, 3.5 flash lite tiene 15 Peak requests per minute (RPM), 250k Peak input tokens per minute (TPM) y 500 Peak requests per day (RPD)
Número: sin schema, 0/30 parseables directo; con response_schema, 30/30.
Causa del fallo: el modelo envuelve el JSON en un bloque de código markdown.
Decisión: usar response_schema. Con ese modo el contrato de salida lo garantiza la API y no depende de limpiar texto con regex, que se rompe cuando el modelo cambia de formato.
Alternativa descartada: pedir JSON en el prompt y limpiar los bloques antes de validar. Es la opción que probaría la mayoría, y la comparación del paso opcional te daría su porcentaje real si querés tenerlo.

## Día 3 — 10/12/26 — 1h

tokens prompt=30 salida=74 total=104
tokens prompt=31 salida=103 total=134
tokens prompt=29 salida=78 total=107

stream, primer fragmento (mediana): 0.70s
stream, total (mediana): 1.81s
sin stream, total (mediana): 1.33s

## Día 4 — 11/12/26 — 1h

Decidí: SQLite de la biblioteca estándar, con transición atómica y respuesta 409 si ya fue revisado.
Alternativas que descarté: un diccionario en memoria (se pierde al reiniciar, y en Docker el volumen no serviría) y Postgres (demasiado para este caso).

## Día 5 — 11/12/26 — 1.5h

Principio de diseño: lo que se puede arreglar de forma determinística (datos personales, hashtags) se arregla en código. Lo que requiere reescribir (texto largo, afirmaciones prohibidas) se reintenta una vez. Si sigue mal, se usa el respaldo.

Prueba Resultado Llamadas Tokens
promo 2x1 los martes corregido 1 121
Afirmaciones prohibidas reintentado 2 315
Email y teléfono corregido 1 149

## Día 0 — fecha — duración

- Qué hice:
- Qué decidí y por qué:
- Qué alternativa descarté:
- Qué falló y cómo lo corregí:
- Número que medí (qué, antes → después):
