import re
from app.schemas import Draft

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\w)\+?\d(?:[\s().-]?\d){7,13}(?!\w)")
PLACEHOLDER = "[dato removido]"
MAX_HASHTAGS = 5

BANNED = [
    ("garantizado", r"\bgarantizad[oa]s?\b"),
    ("garantizamos", r"\bgarantizamos\b"),
    ("100% seguro", r"\b100\s?%\s?seguro\b"),
    ("sin riesgo", r"\bsin riesgos?\b"),
    ("resultados asegurados", r"\bresultados? asegurados?\b"),
    ("milagroso", r"\bmilagros[oa]s?\b"),
]

def redact_pii(text: str) -> str:
    text = EMAIL_RE.sub(PLACEHOLDER, text)
    return PHONE_RE.sub(PLACEHOLDER, text)

def normalize_hashtags(tags: list[str]) -> list[str]:
    out = []
    for tag in tags:
        clean = "#" + re.sub(r"\W+", "", tag.lstrip("#"))
        if len(clean) > 1 and clean not in out:
            out.append(clean)
    return out[:MAX_HASHTAGS]

def sanitize(draft: Draft) -> tuple[Draft, bool]:
    new = Draft(text=redact_pii(draft.text), hashtags=normalize_hashtags(draft.hashtags))
    return new, (new.text != draft.text or new.hashtags != draft.hashtags)

def find_violations(draft: Draft, max_chars: int) -> list[str]:
    found = []
    if not draft.text.strip():
        found.append("el texto está vacío")
    if len(draft.text) > max_chars:
        found.append(f"el texto supera {max_chars} caracteres ({len(draft.text)})")
    for label, pattern in BANNED:
        if re.search(pattern, draft.text, re.IGNORECASE):
            found.append(f"contiene la afirmación prohibida '{label}'")
    return found

def safe_fallback(max_chars: int) -> Draft:
    return Draft(text="¡Pronto novedades! Seguinos."[:max_chars], hashtags=[])