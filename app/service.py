from dataclasses import dataclass, field
from app import guardrails
from app.llm import generate_draft
from app.schemas import Draft

@dataclass
class GuardedResult:
    draft: Draft
    outcome: str # "ok", "corregido", "reintentado" o "respaldo"
    violations: list[str] = field(default_factory=list)
    total_tokens: int = 0
    llm_calls: int = 0
    prompt_tokens: int = 0

def create_guarded_draft(topic: str, tone: str, max_chars: int, use_guardrails: bool = True) -> GuardedResult:
    first = generate_draft(topic, tone, max_chars)
    tokens, ptokens, calls = first.total_tokens, first.prompt_tokens, 1
    if not use_guardrails:
        return GuardedResult(first.draft, "ok", [], tokens, calls, ptokens)
    draft, changed = guardrails.sanitize(first.draft)
    violations = guardrails.find_violations(draft, max_chars)
    if not violations:
        return GuardedResult(draft, "corregido" if changed else "ok", [], tokens, calls, ptokens)
    
    correction = "; ".join(violations) + ". Reescribí el post cumpliendo esas reglas."
    second = generate_draft(topic, tone, max_chars, correction)
    tokens += second.total_tokens
    ptokens += second.prompt_tokens
    calls += 1
    draft2, _ = guardrails.sanitize(second.draft)
    remaining = guardrails.find_violations(draft2, max_chars)
    if not remaining:
        return GuardedResult(draft2, "reintentado", violations, tokens, calls, ptokens)
    return GuardedResult(guardrails.safe_fallback(max_chars), "respaldo", violations + remaining, tokens, calls, ptokens)
