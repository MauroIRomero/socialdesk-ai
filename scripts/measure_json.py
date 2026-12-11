import time
from google import genai
from google.genai import types
from pydantic import ValidationError
from app.config import get_settings
from app.schemas import Draft

def load_topics(path="data/prompts.txt"):
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def run(mode, topics):
    s = get_settings()
    client = genai.Client(api_key=s.gemini_api_key)
    ok = errors = shown = 0
    for t in topics:
        base = f"Escribi un post para redes sociales sobre: {t}. Tono: cercano. Maximo 280 caracteres."
        if mode == "prompt":
            contents = base + ' Responde solo con JSON con las claves "text" (string) y "hashtag" (lista de strings).'
            config = None
        else:
            contents = base
            config = types.GenerateContentConfig(
                response_mime_type="application/json", response_schema=Draft
            )
        try:
            resp = client.models.generate_content(
                model=s.llm_model, contents=contents, config=config
            )
        except Exception as exc:
            errors += 1
            print(f" error de API: {exc}")
            time.sleep(6)
            continue
        try:
            Draft.model_validate_json(resp.text)
            ok += 1
        except (ValidationError, ValueError, TypeError):
            if shown < 2:
                print(f" invalido ({mode}): {str(resp.text)[:200]!r}")
                shown += 1
        time.sleep(6)
    return ok, errors

if __name__ == "__main__":
    topics = load_topics()
    for mode in ("prompt", "schema"):
        ok, errors = run(mode, topics)
        valid_base = len(topics) - errors
        print(f"{mode}: {ok}/{valid_base} válidos ({ok / valid_base:.0%}), {errors} errores de API")