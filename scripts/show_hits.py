import sys
from app.rag.query import to_english
from app.rag.retrieve import retrieve_with_best

question = " ".join(sys.argv[1:])
hits, best = retrieve_with_best(to_english(question), k=6)
print(f"mejor distancia: {best:.3f}")
for i, h in enumerate(hits, start=1):
    print(f"\n[{i}] {h.distance:.3f} {h.url}\n    {h.title} > {h.heading}\n    {h.text[:300]!r}")