import collections
from concurrent.futures import ThreadPoolExecutor
import httpx

URL = "http://127.0.0.1:8000/posts/draft"

def one(i):
    try:
        return httpx.post(URL, json={"topic": f"promo número {i} de la semana"}, timeout=120).status_code
    except Exception:
        return "error"

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=20) as pool:
        codes = list(pool.map(one, range(20)))
    print(collections.Counter(codes))