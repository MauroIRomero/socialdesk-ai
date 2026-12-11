from fastapi.testclient import TestClient
from app.main import app
from app.schemas import Draft

client = TestClient(app)

def test_healt():
    assert client.get("/health").json() == {"status": "ok"}

def test_draft_ok(monkeypatch):
    monkeypatch.setattr("app.main.generate_draft", lambda topic, tone, max_chars: Draft(text="hola", hashtags=["#X"]))
    r = client.post("/posts/draft/", json={"topic": "lanzamiento de cafe", "tone": "cercano"})
    assert r.json()["text"] == "hola"

def test_draft_llm_down(monkeypatch):
    def boom(topic, tone, max_chars):
        raise RuntimeError("caído")
    monkeypatch.setattr("app.main.generate_draft", boom)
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