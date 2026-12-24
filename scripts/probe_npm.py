import time

import httpx


def timed(label, client):
    for i in range(3):
        t = time.perf_counter()
        r = client.get("https://registry.npmjs.org/react/latest")
        print(label, i + 1, r.status_code, round((time.perf_counter() - t) * 1000), "ms")


timed("ipv4", httpx.Client(timeout=15, transport=httpx.HTTPTransport(local_address="0.0.0.0")))
timed("default", httpx.Client(timeout=15))
