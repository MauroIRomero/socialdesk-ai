import sys
import time
from pathlib import Path
from app.rag.chunking import chunk_text
from app.rag.index import index_chunks

MAX_CHARS = 1200
SOURCES = {
    "react": {"root": "data/raw/react.dev",
              "dirs": ["src/content/learn", "src/content/reference/react"],
              "exts": {".md"}},
    "storybook": {"root": "data/raw/storybook", "dirs": ["docs"], "exts": {".md", ".mdx"}},
}

def collect(cfg, limit=None):
    root = Path(cfg["root"])
    files = []
    for d in cfg["dirs"]:
        base = root / d
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            rel_parts = p.relative_to(root).parts
            if p.suffix in cfg["exts"] and not any(part.startswith("_") for part in rel_parts):
                files.append(p)
    return files[:limit] if limit else files

if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--max-chars", type=int, default=MAX_CHARS)
    ap.add_argument("--collection", default="docs")
    args = ap.parse_args()

    all_chunks = []
    for source, cfg in SOURCES.items():
        files = collect(cfg, args.limit)
        if not files:
            print(f"{source}: no se encontraron archivos en {cfg['root']}")
            continue
        src_chunks = []
        for p in files:
            rel = p.relative_to(cfg["root"]).as_posix()
            text = p.read_text(encoding="utf-8", errors="ignore")
            src_chunks += chunk_text(text, source, rel, args.max_chars)
        if not src_chunks:
            print(f"{source}: {len(files)} archivos pero 0 chunks")
            continue
        sizes = [len(c.text) for c in src_chunks]
        print(f"{source}: {len(files)} archivos, {len(src_chunks)} chunks, "
              f"tamaño medio {sum(sizes) / len(sizes):.0f} caracteres, máximo {max(sizes)}")
        all_chunks += src_chunks
    if all_chunks:
        t0 = time.perf_counter()
        total = index_chunks(all_chunks, name=args.collection, reset=True)
        print(f"indexados {total} chunks en la colección '{args.collection}' en {time.perf_counter() - t0:.0f} s")