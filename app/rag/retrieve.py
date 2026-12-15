from dataclasses import dataclass
from app.rag.index import DEFAULT_COLLECTION, get_collection

@dataclass
class Hit:
    text: str
    title: str
    heading: str
    url: str
    distance: float

def dedupe_by_url(hits: list[Hit]) -> list[Hit]:
    seen, out = set(), []
    for h in sorted(hits, key=lambda h: h.distance):
        if h.url not in seen:
            seen.add(h.url)
            out.append(h)
    return out

def retrieve(question: str, k: int = 4, fetch: int = 12, collection_name: str = DEFAULT_COLLECTION) -> list[Hit]:
    res = get_collection(collection_name).query(query_texts=[question], n_results=fetch)
    hits = [
        Hit(text=doc, title=m["title"], heading=m["heading"], url=m["url"], distance=d)
        for doc, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]
    return dedupe_by_url(hits)[:k]