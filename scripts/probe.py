import sys
from app.rag.index import get_collection

N = 8
query = " ".join(sys.argv[1:]) or "how do I keep state in a component"
res = get_collection().query(query_texts=[query], n_results=N)
for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
    print(f"{dist:.3f}  {meta['title']} > {meta['heading']}\n       {meta['url']}")