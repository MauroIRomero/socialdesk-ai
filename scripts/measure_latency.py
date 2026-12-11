import statistics
import time
import httpx

BASE = "http://127.0.0.1:8000"
TOPIC = "promo de fin de semana"
MAX_CHARS = 1000
RUNS = 5

def stream_once():
    t0 = time.perf_counter()
    first = None
    with httpx.stream(
        "GET", f"{BASE}/posts/draft/stream",
        params={"topic": TOPIC, "max_chars": MAX_CHARS},
        timeout=60
    ) as r:
        for line in r.iter_lines():
            if line.startswith("data:") and first is None:
                first = time.perf_counter() - t0
    return first, time.perf_counter() - t0

def blocking_once():
    t0 = time.perf_counter()
    httpx.post(
        f"{BASE}/posts/draft",
        json={"topic": TOPIC, "max_chars": MAX_CHARS},
        timeout=60
    ).raise_for_status()
    return time.perf_counter() - t0

if __name__ == "__main__":
    s = [stream_once() for _ in range(RUNS)]
    b = [blocking_once() for _ in range(RUNS)]
    firsts = [x[0] for x in s if x[0] is not None]
    print(f"stream, primer fragmento (mediana): {statistics.median(firsts):.2f}s")
    print(f"stream, total (mediana): {statistics.median(x[1] for x in s):.2f}s")
    print(f"sin stream, total (mediana): {statistics.median(b):.2f}s")