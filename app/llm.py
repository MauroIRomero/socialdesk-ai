import logging
from google import genai
from google.genai import types
from app.config import get_settings
from app.schemas import Draft

logger = logging.getLogger("uvicorn.error")

def generate_draft(topic: str, tone: str, max_chars: int) -> Draft:
    s = get_settings()
    client = genai.Client(api_key=s.gemini_api_key)
    prompt = f"Escribi un post para redes sociales sobre: {topic}. Tono: {tone}. Maximo {max_chars} caracteres."
    resp = client.models.generate_content(
        model=s.llm_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Draft,
        ),
    )
    u = resp.usage_metadata
    if u:
        logger.info("tokens prompt=%s salida=%s total=%s", u.prompt_token_count, u.candidates_token_count, u.total_token_count)
    return Draft.model_validate_json(resp.text)

def stream_draft(topic: str, tone: str, max_chars: int):
    s = get_settings()
    client = genai.Client(api_key=s.gemini_api_key)
    prompt = f"Escribí un post para redes sociales sobre: {topic}. Tono: {tone}. Máximo {max_chars} caracteres."
    for chunk in client.models.generate_content_stream(model=s.llm_model, contents=prompt):
        if chunk.text:
            yield chunk.text