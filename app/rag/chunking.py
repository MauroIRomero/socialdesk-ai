import re
from dataclasses import dataclass
from pathlib import Path

FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
TITLE = re.compile(r"^title:\s*(.+?)\s*$", re.MULTILINE)
SANDPACK = re.compile(r"<Sandpack.*?</Sandpack>", re.DOTALL)
IMPORT_LINE = re.compile(r"^import .*$", re.MULTILINE)
JSX_TAG = re.compile(r"</?[A-Z][A-Za-z0-9]*[^>]*>")
HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
ANCHOR = re.compile(r"\s*\{/\*.*?\*/\}")
MIN_CHARS = 60

@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict

def to_url(source: str, rel_path: str) -> str:
    p = re.sub(r"\.mdx?$", "", rel_path.replace("\\", "/"))
    if source == "react":
        p = p.removeprefix("src/content/")
        base = "https://react.dev/"
    else:
        p = p.removeprefix("docs/")
        base = "https://storybook.js.org/docs/"
    if p.endswith("/index"):
        p = p[: -len("/index")]
    elif p == "index":
        p = ""
    return (base + p).rstrip("/")

def _clean(text: str):
    text = text.replace("\r\n", "\n")
    title = None
    m = FRONT_MATTER.match(text)
    if m:
        t = TITLE.search(m.group(1))
        if t:
            title = t.group(1).strip("'\"")
        text = text[m.end():]
    text = SANDPACK.sub("", text)
    text = IMPORT_LINE.sub("", text)
    text = JSX_TAG.sub("", text)
    text = ANCHOR.sub("", text)
    return title, text

def _sections(text: str, default_heading: str):
    sections, heading, buf, in_fence = [], default_heading, [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(line)
        if m:
            sections.append((heading, "\n".join(buf).strip()))
            heading, buf = m.group(2), []
        else:
            buf.append(line)
    sections.append((heading, "\n".join(buf).strip()))
    return [(h, b) for h, b in sections if len(b) >= MIN_CHARS]

def _split(body: str, max_chars: int):
    if len(body) <= max_chars:
        return [body]
    pieces, current = [], ""
    for para in body.split("\n\n"):
        while len(para) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.append(para[:max_chars])
            para = para[max_chars:]
        if current and len(current) + len(para) + 2 > max_chars:
            pieces.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        pieces.append(current)
    return [p for p in pieces if p.strip()]

def chunk_text(text: str, source: str, rel_path: str, max_chars: int = 1200) -> list[Chunk]:
    rel_path = rel_path.replace("\\", "/")
    title, body = _clean(text)
    title = title or Path(rel_path).stem
    url = to_url(source, rel_path)
    chunks = []
    for heading, section in _sections(body, title):
        for part in _split(section, max_chars):
            chunks.append(Chunk(
                id=f"{source}:{rel_path}:{len(chunks)}",
                text=f"{title} > {heading}\n{part}",
                metadata={"source": source, "path": rel_path, "title": title,
                          "heading": heading, "url": url},
            ))
    return chunks