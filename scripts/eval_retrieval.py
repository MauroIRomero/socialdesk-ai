import argparse
import json
import statistics
from app.config import get_settings
from app.rag.query import to_english
from app.rag.retrieve import retrieve_with_best

PREFIX = {"react/": "https://react.dev/", "sb/": "https://storybook.js.org/docs/"}
KS = (1, 3, 4, 6, 8)

def expand(path: str) -> str:
    for short, full in PREFIX.items():
        if path.startswith(short):
            return full + path[len(short):]
    return path

def load_cases(path: str = "data/rag_eval.json") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        cases = json.load(f)
    for c in cases:
        c["expected"] = [expand(p) for p in c.get("expected", [])]
    return cases

def first_rank(urls: list[str], expected: list[str]):
    for i, u in enumerate(urls, start=1):
        if u in expected:
            return i
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", default="docs")
    ap.add_argument("--hybrid", action="store_true")
    ap.add_argument("--translate", action="store_true")
    args = ap.parse_args()
    threshold = get_settings().rag_max_distance
    label = args.collection + ("+hibrida" if args.hybrid else "") + ("+traduccion" if args.translate else "")

    rows = []
    for c in load_cases():
        q = to_english(c["question"]) if args.translate else c["question"]
        hits, best = retrieve_with_best(q, k=8, fetch=20, collection_name=args.collection, hybrid=args.hybrid)
        urls = [h.url for h in hits]
        rows.append({
            "id": c["id"], "kind": c["kind"], "question": c["question"], "query": q,
            "rank": first_rank(urls, c["expected"]) if c["expected"] else None,
            "best": best, "urls": urls,
        })

    for kind in ("en", "es"):
        g = [r for r in rows if r["kind"] == kind]
        hits_at = " ".join(
            f"hit@{k}={sum(1 for r in g if r['rank'] and r['rank'] <= k) / len(g):.0%}" for k in KS
        )
        mrr = statistics.mean((1 / r["rank"]) if r["rank"] else 0 for r in g)
        false_rej = sum(1 for r in g if r["best"] is None or r["best"] > threshold)
        bests = [r["best"] for r in g if r["best"] is not None]
        print(f"[{label}] {kind}: {hits_at} MRR={mrr:.2f} rechazos falsos={false_rej}/{len(g)} "
              f"mejor distancia {min(bests):.3f} a {max(bests):.3f}")
    ood = [r for r in rows if r["kind"] == "ood"]
    rejected = sum(1 for r in ood if r["best"] is None or r["best"] > threshold)
    obests = [r["best"] for r in ood if r["best"] is not None]
    print(f"[{label}] ood: rechazadas {rejected}/{len(ood)} mejor distancia {min(obests):.3f} a {max(obests):.3f}")

    out = f"data/rag_eval_{label.replace('+', '_')}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()