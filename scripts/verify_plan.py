import json
import sys
from pathlib import Path

import httpx


def exists(pkg: str, ver: str) -> bool:
    url = "https://registry.npmjs.org/" + pkg.replace("/", "%2F") + "/" + ver
    return httpx.get(url, timeout=10).status_code == 200


for path in sys.argv[1:]:
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    for it in plan["items"]:
        if it["action"] == "upgrade":
            ok = exists(it["package"], it["target"].lstrip("^~"))
        elif it["action"] == "replace":
            ok = exists(it["target"], "latest")
        else:
            continue
        print(f"{plan['project']:9} {it['package']:26} -> {it['target']:10} {'OK' if ok else 'NO EXISTE'}")