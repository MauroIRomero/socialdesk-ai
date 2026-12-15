from app.rag.index import get_collection
from scripts.eval_retrieval import load_cases

col = get_collection()
missing = [
    (c["id"], url)
    for c in load_cases() for url in c["expected"]
    if not col.get(where={"url": url}, limit=1)["ids"]
]
print("Páginas esperadas que NO están en el índice:" if missing else "Todas las páginas esperadas existen en el índice.")
for cid, url in missing:
    print(f"  pregunta {cid}: {url}")