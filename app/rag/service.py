from app.config import get_settings
from app.rag.answer import NO_SE, check_citations, generate_answer
from app.rag.models import AskResponse, Source
from app.rag.query import to_english
from app.rag.retrieve import retrieve_with_best

def ask(question: str, k: int = 4, use_threshold: bool = True,
        hybrid: bool | None = None, translate: bool | None = None,
        collection: str | None = None, max_distance: float | None = None,
        per_url: int | None = None, fetch: int | None = None,
        english_prompt: bool = False) -> AskResponse:
    s = get_settings()
    hybrid = s.rag_hybrid if hybrid is None else hybrid
    translate = s.rag_translate if translate is None else translate
    collection = collection or s.rag_collection
    limit = s.rag_max_distance if max_distance is None else max_distance
    per_url = s.rag_per_url if per_url is None else per_url
    fetch = s.rag_fetch if fetch is None else fetch

    query = to_english(question) if translate else question
    hits, best = retrieve_with_best(query, k=k, fetch=fetch, collection_name=collection,
                                    hybrid=hybrid, per_url=per_url)
    urls = [h.url for h in hits]
    if not hits or (use_threshold and best > limit):
        return AskResponse(outcome="sin_evidencia", answer=NO_SE, best_distance=best, retrieved=urls)

    prompt_question = question
    if english_prompt and query != question:
        prompt_question = f"{question}\n(Traducción al inglés: {query})"
    res = generate_answer(prompt_question, hits)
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