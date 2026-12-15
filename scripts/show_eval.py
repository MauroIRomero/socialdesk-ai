import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    rows = json.load(f)
for r in sorted(rows, key=lambda r: r["best"] if r["best"] is not None else 9):
    print(f"{r['best']:.3f}  {r['kind']:>3}  rank={r['rank']}  {r['question']}")