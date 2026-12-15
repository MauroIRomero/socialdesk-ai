from app.config import get_settings
from app.rag.answer import NO_SE, check_citations, generate_answer
from app.rag.models import AskResponse, Source
from app.rag.retrieve import retrieve

def ask(question: str, k: int = 4, use_threshold: bool = True) -> AskResponse:
    hits = retrieve(question, k=k)
    urls = [h.url for h in hits]
    best = hits[0].distance if hits else None
    if not hits or (use_threshold and best > get_settings().rag_max_distance):
        return AskResponse(outcome="sin_evidencia", answer=NO_SE, best_distance=best, retrieved=urls)

    res = generate_answer(question, hits)
    a = res.answer
    if not a.enough_evidence:
        return AskResponse(outcome="sin_respuesta_en_fuentes", answer=NO_SE,
                           best_distance=best, tokens=res.total_tokens, retrieved=urls)

    problems = check_citations(a, len(hits))
    used = [n for n in dict.fromkeys(a.sources_used) if 1 <= n <= len(hits)]
    sources = [
        Source(n=n, title=hits[n - 1].title, heading=hits[n - 1].heading,
               url=hits[n - 1].url, distance=hits[n - 1].distance)
        for n in used
    ]
    return AskResponse(
        outcome="respondida" if not problems else "respondida_con_advertencias",
        answer=a.answer, sources=sources, best_distance=best,
        tokens=res.total_tokens, warnings=problems, retrieved=urls,
    )