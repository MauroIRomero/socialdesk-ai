import argparse
import json
import statistics
import time
from collections import Counter
from app.rag.service import ask
from scripts.eval_retrieval import load_cases

SLEEP = 6

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--collection", default="docs")
    ap.add_argument("--hybrid", action="store_true")
    ap.add_argument("--translate", action="store_true")
    ap.add_argument("--max-distance", type=float, default=None)
    ap.add_argument("--per-url", type=int, default=None)
    ap.add_argument("--fetch", type=int, default=None)
    ap.add_argument("--english-prompt", action="store_true")
    ap.add_argument("--kinds", default="en,es,ood")
    args = ap.parse_args()
    kinds = set(args.kinds.split(","))
    label = f"k{args.k}_{args.collection}" + ("_hibrida" if args.hybrid else "") + ("_trad" if args.translate else "") + (f"_d{args.max_distance}" if args.max_distance else "") + (f"_u{args.per_url}" if args.per_url else "") + (f"_f{args.fetch}" if args.fetch else "") + ("_enprompt" if args.english_prompt else "") + ("" if kinds == {"en", "es", "ood"} else "_" + "".join(sorted(kinds)))

    rows = []
    for c in load_cases():
        if c["kind"] not in kinds:
            continue
        r = ask(c["question"], k=args.k, hybrid=args.hybrid, translate=args.translate,
                collection=args.collection, max_distance=args.max_distance,
                per_url=args.per_url, fetch=args.fetch, english_prompt=args.english_prompt)
        urls = [s.url for s in r.sources]
        rows.append({
            "id": c["id"], "kind": c["kind"], "question": c["question"],
            "outcome": r.outcome, "answer": r.answer, "sources": urls,
            "cited_ok": bool(set(urls) & set(c["expected"])), "tokens": r.tokens,
            "warnings": r.warnings,
        })
        if r.tokens:
            time.sleep(SLEEP)

    for kind in ("en", "es"):
        g = [r for r in rows if r["kind"] == kind]
        answered = [r for r in g if r["outcome"].startswith("respondida")]
        cited = sum(1 for r in answered if r["cited_ok"])
        print(f"[{label}] {kind}: respondidas {len(answered)}/{len(g)}, "
              f"con la página esperada citada {cited}/{len(answered) or 1}, "
              f"con advertencias {sum(1 for r in answered if r['warnings'])}, "
              f"resultados {dict(Counter(r['outcome'] for r in g))}")
    ood = [r for r in rows if r["kind"] == "ood"]
    print(f"[{label}] ood: rechazadas {sum(1 for r in ood if not r['outcome'].startswith('respondida'))}/{len(ood)}")
    spent = [r["tokens"] for r in rows if r["tokens"]]
    print(f"[{label}] tokens promedio por consulta con LLM: {statistics.mean(spent):.0f} ({len(spent)} llamadas)")

    with open(f"data/rag_answers_{label}.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()