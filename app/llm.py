import logging
import threading
from dataclasses import dataclass
from google import genai
from google.genai import types
from pydantic import ValidationError
from app.config import get_settings
from app.resilience import call_with_retry
from app.schemas import Draft

logger = logging.getLogger("uvicorn.error")
_client_instance = None
_client_lock = threading.Lock()

@dataclass
class LLMResult:
    draft: Draft
    total_tokens: int
    prompt_tokens: int = 0


def _client():
    global _client_instance
    if _client_instance is None:
        with _client_lock:
            if _client_instance is None:
                _client_instance = genai.Client(api_key=get_settings().gemini_api_key)
    return _client_instance

def _prompt(topic: str, tone: str, max_chars: int) -> str:
    return f"Escribí un post para redes sociales sobre: {topic}. Tono: {tone}. Máximo {max_chars} caracteres."

def _generate(prompt: str, max_tokens: int) -> LLMResult:
    client = _client()
    resp = client.models.generate_content(
        model=get_settings().llm_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Draft,
            max_output_tokens=max_tokens,
        ),
    )
    u = resp.usage_metadata
    total = (u.total_token_count or 0) if u else 0
    prompt_t = (u.prompt_token_count or 0) if u else 0
    logger.info("tokens=%s", total)
    return LLMResult(Draft.model_validate_json(resp.text or "{}"), total, prompt_t)

def generate_draft(topic: str, tone: str, max_chars: int, correction: str | None = None) -> LLMResult:
    prompt = _prompt(topic, tone, max_chars)
    if correction:
        prompt += f" Corrección obligatoria: {correction}"
    limit = [get_settings().max_output_tokens]

    def once():
        try:
            return _generate(prompt, limit[0])
        except ValidationError:
            limit[0] *= 2 # probable JSON truncado: reintentar con más margen
            raise

    result = call_with_retry(once, attempts=get_settings().llm_retry_attempts)
    if result is None:
        raise RuntimeError("LLM call failed after all retry attempts")
    
    return result

def stream_draft(topic: str, tone: str, max_chars: int):
    client = _client()
    for chunk in client.models.generate_content_stream(
        model=get_settings().llm_model, contents=_prompt(topic, tone, max_chars)
    ):
        if chunk.text:
            yield chunk.text