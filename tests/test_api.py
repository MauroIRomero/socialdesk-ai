from fastapi.testclient import TestClient
from app.main import app
from app.schemas import Draft
from app.service import GuardedResult
from app.rag.models import AskResponse

client = TestClient(app)

def test_healt():
    assert client.get("/health").json() == {"status": "ok"}

def test_draft_ok(monkeypatch):
    _fake_llm(monkeypatch)
    r = client.post("/posts/draft/", json={"topic": "lanzamiento de cafe", "tone": "cercano"})
    assert r.status_code == 200
    assert r.json()["text"] == "hola"

def test_draft_llm_down(monkeypatch):
    def boom(t, tone, m):
        raise RuntimeError("caído")
    monkeypatch.setattr("app.main.create_guarded_draft", boom)
    r = client.post("/posts/draft", json={"topic": "café de especialidad"})
    assert r.status_code == 503

def test_draft_invalid_tone():
    r = client.post("/posts/draft/", json={"topic": "cafe", "tone": "enojado"})
    assert r.status_code == 422

def test_stream_ok(monkeypatch):
    monkeypatch.setattr("app.main.stream_draft", lambda t, tone, m: iter(["Hola ", "mundo"]))
    r = client.get("/posts/draft/stream", params={"topic": "café de especialidad"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert "event: done" in r.text

def test_stream_llm_down(monkeypatch):
    def boom(t, tone, m):
        raise RuntimeError("caído")
        yield  # esta línea hace que sea un generador

    monkeypatch.setattr("app.main.stream_draft", boom)
    r = client.get("/posts/draft/stream", params={"topic": "café de especialidad"})
    assert "event: error" in r.text

def _fake_llm(monkeypatch):
    monkeypatch.setattr(
        "app.main.create_guarded_draft",
        lambda t, tone, m: GuardedResult(Draft(text="hola", hashtags=["#x"]), "ok", [], 10, 1),
    )

def _create(monkeypatch):
    _fake_llm(monkeypatch)
    return client.post("/posts/draft", json={"topic": "café de especialidad"}).json()

def test_new_draft_is_pending(monkeypatch):
    created = _create(monkeypatch)
    assert created["status"] == "pendiente"

def test_approve_flow(monkeypatch):
    created = _create(monkeypatch)
    r = client.post(f"/posts/{created['id']}/approve", json={"note": "ok"})
    assert r.status_code == 200
    assert r.json()["status"] == "aprobado"
    assert client.get(f"/posts/{created['id']}").json()["reviewer_note"] == "ok"

def test_cannot_review_twice(monkeypatch):
    created = _create(monkeypatch)
    client.post(f"/posts/{created['id']}/approve")
    r = client.post(f"/posts/{created['id']}/reject", json={"note": "mejor no"})
    assert r.status_code == 409

def test_review_not_found():
    assert client.post("/posts/999/approve").status_code == 404

def test_ask_endpoint(monkeypatch):
    monkeypatch.setattr("app.main.ask", lambda q, k=4: AskResponse(outcome="respondida", answer="ok [1]"))
    r = client.post("/ask", json={"question": "how do I keep state"})
    assert r.status_code == 200 and r.json()["outcome"] == "respondida"

def test_ask_validation():
    assert client.post("/ask", json={"question": "a"}).status_code == 422