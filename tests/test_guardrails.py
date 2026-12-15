from app.guardrails import sanitize, find_violations, safe_fallback
from app.llm import LLMResult
from app.schemas import Draft
from app.service import create_guarded_draft

def test_redacts_email_and_phone():
    d = Draft(text="Escribinos a hola@acme.com o llamá al +54 223 555 1234", hashtags=["#cafe"])
    clean, changed = sanitize(d)
    assert changed
    assert "hola@acme.com" not in clean.text
    assert "555 1234" not in clean.text

def test_hashtags_normalized_and_capped():
    d = Draft(text="ok", hashtags=["cafe", "#cafe", "#a b", "#c", "#d", "#e", "#f"])
    clean, _ = sanitize(d)
    assert len(clean.hashtags) == 5
    assert all(h.startswith("#") for h in clean.hashtags)
    assert len(set(clean.hashtags)) == 5

def test_flags_banned_claims_and_length():
    d = Draft(text="Café garantizado " + "x" * 300, hashtags=[])
    v = find_violations(d, 280)
    assert any("garantizado" in x for x in v)
    assert any("caracteres" in x for x in v)

def test_clean_text_has_no_violations():
    assert find_violations(Draft(text="Pasá por un café", hashtags=[]), 280) == []

def test_fallback_is_safe():
    assert find_violations(safe_fallback(60), 60) == []

def _llm_returning(*texts):
    calls = iter(texts)
    def fake(topic, tone, max_chars, correction=None):
        return LLMResult(Draft(text=next(calls), hashtags=["#x"]), 50)
    return fake

def test_retry_fixes_violation(monkeypatch):
    monkeypatch.setattr("app.service.generate_draft", _llm_returning("Café garantizado", "Café rico"))
    r = create_guarded_draft("café", "cercano", 280)
    assert r.outcome == "reintentado"
    assert r.llm_calls == 2 and r.total_tokens == 100

def test_fallback_when_retry_fails(monkeypatch):
    monkeypatch.setattr("app.service.generate_draft", _llm_returning("Café garantizado", "Sigue garantizado"))
    assert create_guarded_draft("café", "cercano", 280).outcome == "respaldo"

def test_guardrails_off_returns_raw(monkeypatch):
    monkeypatch.setattr("app.service.generate_draft", _llm_returning("Café garantizado"))
    r = create_guarded_draft("café", "cercano", 280, use_guardrails=False)
    assert r.draft.text == "Café garantizado" and r.llm_calls == 1