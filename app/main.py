import json
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from app.schemas import DraftRequest, Draft
from app.llm import generate_draft, stream_draft

app = FastAPI(title="SocialDesk AI (ficticio)")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/posts/draft", response_model=Draft)
def draft_post(req: DraftRequest):
    try:
        return generate_draft(req.topic, req.tone, req.max_chars)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="El servicio de LLM no esta disponible") from exc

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