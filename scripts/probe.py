import sys
from app.rag.index import get_collection

query = " ".join(sys.argv[1:]) or "how do I keep state in a component"
res = get_collection().query(query_texts=[query], n_results=3)
for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
    print(f"{dist:.3f}  {meta['title']} > {meta['heading']}\n       {meta['url']}")