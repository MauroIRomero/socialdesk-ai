import logging
from dataclasses import dataclass
from google import genai
from google.genai import types
from functools import lru_cache
from app.config import get_settings
from app.schemas import Draft

logger = logging.getLogger("uvicorn.error")

@dataclass
class LLMResult:
    draft: Draft
    total_tokens: int

@lru_cache
def _client():
    return genai.Client(api_key=get_settings().gemini_api_key)

def _prompt(topic: str, tone: str, max_chars: int) -> str:
    return f"Escribí un post para redes sociales sobre: {topic}. Tono: {tone}. Máximo {max_chars} caracteres."

def generate_draft(topic: str, tone: str, max_chars: int, correction: str | None = None) -> LLMResult:
    prompt = _prompt(topic, tone, max_chars)
    if correction:
        prompt += f" Corrección obligatoria: {correction}"
    resp = _client().models.generate_content(
        model=get_settings().llm_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Draft,
        ),
    )
    u = resp.usage_metadata
    tokens = (u.total_token_count or 0) if u else 0
    logger.info("tokens=%s", tokens)
    return LLMResult(Draft.model_validate_json(resp.text or "{}"), tokens)

def stream_draft(topic: str, tone: str, max_chars: int):
    for chunk in _client().models.generate_content_stream(
        model=get_settings().llm_model, contents=_prompt(topic, tone, max_chars)
    ):
        if chunk.text:
            yield chunk.text