import json
import logging
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from app import store
from app.schemas import DraftRequest, StoredDraft, Review
from app.llm import stream_draft
from app.service import create_guarded_draft
from app.rag.models import AskRequest, AskResponse
from app.rag.service import ask

app = FastAPI(title="SocialDesk AI (ficticio)")

logger = logging.getLogger("uvicorn.error")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/posts/draft", response_model=StoredDraft)
def draft_post(req: DraftRequest):
    try:
        result = create_guarded_draft(req.topic, req.tone, req.max_chars)
    except Exception as exc:
        logger.exception("falló la generación del borrador")
        raise HTTPException(status_code=503, detail="El servicio de LLM no esta disponible") from exc
    logger.info("borrador resultado=%s llamadas=%s tokens=%s violaciones=%s",
                result.outcome, result.llm_calls, result.total_tokens, result.violations)
    return store.create_draft(result.draft.text, result.draft.hashtags)

@app.get("/posts/{draft_id}", response_model=StoredDraft)
def get_post(draft_id: int):
    draft = store.get_draft(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Borrador no encontrado")
    return draft

def _review(draft_id: int, new_status: str, review: Review | None):
    if store.get_draft(draft_id) is None:
        raise HTTPException(status_code=404, detail="Borrador no encontrado")
    note = review.note if review else None
    if not store.set_status(draft_id, new_status, note):
        raise HTTPException(status_code=409, detail="El borrador ya fue revisado")
    return store.get_draft(draft_id)

@app.post("/posts/{draft_id}/approve", response_model=StoredDraft)
def approve_post(draft_id: int, review: Review | None = None):
    return _review(draft_id, "aprobado", review)

@app.post("/posts/{draft_id}/reject", response_model=StoredDraft)
def reject_post(draft_id: int, review: Review | None = None):
    return _review(draft_id, "rechazado", review)

def sse(topic: str, tone: str, max_chars: int):
    try:
        for text in stream_draft(topic, tone, max_chars):
            yield f"data: {json.dumps(text)}\n\n"
        yield "event: done\ndata: ok\n\n"
    except Exception:
        yield "event: error\ndata: llm_unavailable\n\n"

@app.get("/posts/draft/stream")
def draft_stream(
    topic: str = Query(min_length=3, max_length=200),
    tone: str = "cercano",
    max_chars: int = 280,
):
    return StreamingResponse(sse(topic, tone, max_chars), media_type="text/event-stream")

@app.post("/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest):
    try:
        return ask(req.question, k=req.k)
    except Exception as exc:
        logger.exception("falló /ask")
        raise HTTPException(status_code=503, detail="El servicio de consulta no está disponible") from exc