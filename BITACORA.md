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

## Día 0 — fecha — duración

- Qué hice:
- Qué decidí y por qué:
- Qué alternativa descarté:
- Qué falló y cómo lo corregí:
- Número que medí (qué, antes → después):

Para la entrevista: "Con un criterio estricto, 0 de 30 respuestas eran parseables pidiendo JSON por prompt, porque el modelo agregaba bloques de código. Con structured outputs fueron 30 de 30. Descarté limpiar con regex porque deja la validez en manos del formato que decida el modelo".
