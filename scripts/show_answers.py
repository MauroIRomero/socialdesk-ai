import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    answers = json.load(f)
ranks = {}
if len(sys.argv) > 2:
    with open(sys.argv[2], encoding="utf-8") as f:
        ranks = {r["id"]: r["rank"] for r in json.load(f)}

for r in answers:
    if r["kind"] == "ood":
        continue
    answered = r["outcome"].startswith("respondida")
    if not answered or not r["cited_ok"] or r["warnings"]:
        print(f"[{r['id']}] {r['outcome']} | cita esperada: {r['cited_ok']} | puesto en recuperación: {ranks.get(r['id'])}")
        print(f"    {r['question']}")
        print(f"    fuentes: {r['sources']}")
        if r["warnings"]:
            print(f"    advertencias: {r['warnings']}")
        print(f"    respuesta: {r['answer'][:200]}")