from app.rag import service
from app.rag.answer import Answer, AnswerResult, check_citations
from app.rag.retrieve import Hit, dedupe_by_url

class _Settings:
    rag_max_distance = 1.0

def _hit(url, d, title="T", heading="H"):
    return Hit(text=f"{title} > {heading}\ncuerpo", title=title, heading=heading, url=url, distance=d)

def _patch(monkeypatch, hits, answer=None):
    monkeypatch.setattr("app.rag.service.get_settings", lambda: _Settings())
    monkeypatch.setattr("app.rag.service.retrieve", lambda q, k=4: hits)
    called = {"n": 0}
    def fake_generate(question, hits_):
        called["n"] += 1
        return AnswerResult(answer, 100, 80)
    monkeypatch.setattr("app.rag.service.generate_answer", fake_generate)
    return called

def test_dedupe_keeps_best_chunk_per_url():
    out = dedupe_by_url([_hit("a", 0.9), _hit("b", 0.7), _hit("a", 0.6)])
    assert [h.url for h in out] == ["a", "b"]
    assert out[0].distance == 0.6

def test_citation_checks():
    ok = Answer(enough_evidence=True, answer="Usá useState [1].", sources_used=[1])
    assert check_citations(ok, 3) == []
    no_cite = Answer(enough_evidence=True, answer="Usá useState.", sources_used=[1])
    assert "no cita" in " ".join(check_citations(no_cite, 3))
    bad = Answer(enough_evidence=True, answer="Mirá [5].", sources_used=[5])
    assert "no existe" in " ".join(check_citations(bad, 3))
    unlisted = Answer(enough_evidence=True, answer="Mirá [2].", sources_used=[1])
    assert "sources_used" in " ".join(check_citations(unlisted, 3))

def test_far_hits_skip_the_llm(monkeypatch):
    called = _patch(monkeypatch, [_hit("a", 1.4)])
    r = service.ask("best pizza recipe")
    assert r.outcome == "sin_evidencia" and called["n"] == 0

def test_answered_with_sources(monkeypatch):
    ans = Answer(enough_evidence=True, answer="Usá useState [1].", sources_used=[1])
    _patch(monkeypatch, [_hit("https://react.dev/learn/state", 0.6, "State", "Intro")], ans)
    r = service.ask("how do I keep state")
    assert r.outcome == "respondida"
    assert r.sources[0].url == "https://react.dev/learn/state" and r.tokens == 100

def test_model_says_not_enough_evidence(monkeypatch):
    ans = Answer(enough_evidence=False, answer="", sources_used=[])
    _patch(monkeypatch, [_hit("a", 0.8)], ans)
    assert service.ask("something odd").outcome == "sin_respuesta_en_fuentes"

def test_threshold_can_be_disabled(monkeypatch):
    ans = Answer(enough_evidence=False, answer="", sources_used=[])
    called = _patch(monkeypatch, [_hit("a", 1.4)], ans)
    service.ask("best pizza recipe", use_threshold=False)
    assert called["n"] == 1