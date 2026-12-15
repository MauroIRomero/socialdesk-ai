import time
from concurrent.futures import ThreadPoolExecutor
from app import llm

def test_client_is_created_once_under_concurrency(monkeypatch):
    created = []

    def slow_fake_client(api_key):
        time.sleep(0.05)  # agranda la ventana de la carrera
        created.append(1)
        return object()

    monkeypatch.setattr("app.llm._client_instance", None)
    monkeypatch.setattr("app.llm.genai.Client", slow_fake_client)
    with ThreadPoolExecutor(max_workers=20) as pool:
        list(pool.map(lambda _: llm._client(), range(20)))
    assert len(created) == 1