import re
import threading
from dataclasses import dataclass, replace
from app.rag.index import DEFAULT_COLLECTION, get_collection

TOKEN = re.compile(r"\w+")
RRF_K = 60

@dataclass
class Hit:
    text: str
    title: str
    heading: str
    url: str
    distance: float
    id: str = ""

def dedupe_by_url(hits: list[Hit], per_url: int = 1) -> list[Hit]:
    """Deja hasta `per_url` fragmentos por URL, respetando el orden recibido."""
    counts: dict[str, int] = {}
    out = []
    for h in hits:
        if counts.get(h.url, 0) < per_url:
            counts[h.url] = counts.get(h.url, 0) + 1
            out.append(h)
    return out

def vector_candidates(question: str, n: int, collection_name: str) -> list[Hit]:
    res = get_collection(collection_name).query(query_texts=[question], n_results=n)
    return [
        Hit(text=doc, title=m["title"], heading=m["heading"], url=m["url"], distance=d, id=i)
        for i, doc, m, d in zip(res["ids"][0], res["documents"][0],
                                res["metadatas"][0], res["distances"][0])
    ]

_bm25: dict = {}
_lock = threading.Lock()

def _bm25_index(collection_name: str):
    from rank_bm25 import BM25Okapi
    with _lock:
        if collection_name not in _bm25:
            data = get_collection(collection_name).get(include=["documents", "metadatas"])
            hits = [
                Hit(text=doc, title=m["title"], heading=m["heading"], url=m["url"], distance=0.0, id=i)
                for i, doc, m in zip(data["ids"], data["documents"], data["metadatas"])
            ]
            index = BM25Okapi([TOKEN.findall(h.text.lower()) for h in hits])
            _bm25[collection_name] = (index, hits)
        return _bm25[collection_name]

def bm25_candidates(question: str, n: int, collection_name: str) -> list[Hit]:
    index, hits = _bm25_index(collection_name)
    scores = index.get_scores(TOKEN.findall(question.lower()))
    order = sorted(range(len(hits)), key=lambda i: scores[i], reverse=True)[:n]
    return [hits[i] for i in order if scores[i] > 0]

def fuse_rrf(vector_hits: list[Hit], bm25_hits: list[Hit]) -> list[Hit]:
    """Fusión por rango recíproco. Los hallazgos solo de BM25 heredan la peor distancia vectorial."""
    fallback = max((h.distance for h in vector_hits), default=1.0)
    score: dict[str, float] = {}
    keep: dict[str, Hit] = {}
    for rank, h in enumerate(vector_hits, start=1):
        score[h.id] = score.get(h.id, 0.0) + 1 / (RRF_K + rank)
        keep[h.id] = h
    for rank, h in enumerate(bm25_hits, start=1):
        score[h.id] = score.get(h.id, 0.0) + 1 / (RRF_K + rank)
        keep.setdefault(h.id, replace(h, distance=fallback))
    return [keep[i] for i in sorted(score, key=score.get, reverse=True)]

def retrieve_with_best(question: str, k: int = 4, fetch: int = 12, collection_name: str = DEFAULT_COLLECTION, hybrid: bool = False,
                       per_url: int = 1):
    vec = vector_candidates(question, fetch, collection_name)
    best = min((h.distance for h in vec), default=None)
    ranked = fuse_rrf(vec, bm25_candidates(question, fetch, collection_name)) if hybrid else vec
    return dedupe_by_url(ranked, per_url)[:k], best

def retrieve(question: str, k: int = 4, fetch: int = 12,
             collection_name: str = DEFAULT_COLLECTION, hybrid: bool = False,
             per_url: int = 1) -> list[Hit]:
    return retrieve_with_best(question, k, fetch, collection_name, hybrid, per_url)[0]