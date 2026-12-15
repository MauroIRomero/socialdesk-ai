from app.rag.chunking import chunk_text, to_url

SAMPLE = """---
title: Estado
---

import Foo from 'x'

Intro corta del documento que explica qué es el estado en un componente de React.

## Qué es el estado

El estado es la memoria del componente. Cada vez que cambia, React vuelve a renderizar. Esto sirve para guardar datos.

<Sandpack>

```js
const x = 1;
```

</Sandpack>

## Cuándo usarlo

Usalo cuando el valor cambie con el tiempo y afecte lo que se ve en pantalla. No lo uses para valores derivados.
"""

def test_chunks_follow_headings_and_drop_noise():
    chunks = chunk_text(SAMPLE, "react", "src/content/learn/state.md")
    headings = [c.metadata["heading"] for c in chunks]
    assert "Qué es el estado" in headings and "Cuándo usarlo" in headings
    assert all("Sandpack" not in c.text for c in chunks)
    assert all("import Foo" not in c.text for c in chunks)
    assert all(c.metadata["title"] == "Estado" for c in chunks)

def test_long_section_is_split():
    body = "\n\n".join(f"Párrafo número {i} " + "palabra " * 40 for i in range(10))
    text = f"---\ntitle: Largo\n---\n\n## Sección\n\n{body}\n"
    chunks = chunk_text(text, "react", "src/content/learn/largo.md", max_chars=800)
    assert len(chunks) > 1
    assert all(len(c.text) <= 1000 for c in chunks)

def test_to_url():
    assert to_url("react", "src/content/learn/state.md") == "https://react.dev/learn/state"
    assert to_url("react", "src/content/learn/index.md") == "https://react.dev/learn"
    assert to_url("react", "src/content/reference/react/useState.md") == "https://react.dev/reference/react/useState"
    assert to_url("storybook", "docs/writing-stories/args.mdx") == "https://storybook.js.org/docs/writing-stories/args"

def test_anchor_ids_are_removed_from_headings():
    text = (
        "---\ntitle: T\n---\n\n## Mi sección {/*mi-seccion*/}\n\n"
        + "Contenido suficiente para superar el mínimo de caracteres del fragmento. " * 2
    )
    chunks = chunk_text(text, "react", "src/content/learn/t.md")
    assert chunks[0].metadata["heading"] == "Mi sección"