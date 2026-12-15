import json
import re
from pathlib import Path
from app.config import get_settings
from app.llm import _client
from app.resilience import call_with_retry

CACHE_PATH = Path("data/translations.json")
SPANISH_HINTS = re.compile(
    r"[¿¡áéíóúñ]|\b(cómo|como|qué|cuál|cuándo|dónde|para|una|los|las|del|con|por)\b",
    re.IGNORECASE,
)
_cache: dict | None = None

def looks_spanish(text: str) -> bool:
    return bool(SPANISH_HINTS.search(text))

def _load() -> dict:
    global _cache
    if _cache is None:
        _cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}
    return _cache

def to_english(question: str) -> str:
    if not looks_spanish(question):
        return question
    cache = _load()
    if question in cache:
        return cache[question]
    prompt = (
        "Translate this technical question about React or Storybook into English. "
        "Keep code identifiers such as useState, args or decorators unchanged. "
        f"Answer with only the translated question.\n\n{question}"
    )

    def once() -> str:
        resp = _client().models.generate_content(model=get_settings().llm_model, contents=prompt)
        return (resp.text or "").strip()

    text = call_with_retry(once, attempts=get_settings().llm_retry_attempts) or question
    cache[question] = text
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return text