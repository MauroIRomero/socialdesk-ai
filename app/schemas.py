from typing import Literal
from pydantic import BaseModel, Field

class DraftRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=200)
    tone: Literal["formal", "cercano", "humoristico"] = "cercano"
    max_chars: int = Field(default=280, ge=50, le=1000)

class Draft(BaseModel):
    text: str
    hashtags: list[str]

class StoredDraft(Draft):
    id: int
    status: Literal["pendiente", "aprobado", "rechazado"]
    reviewer_note: str | None = None

class Review(BaseModel):
    note: str | None = Field(default=None, max_length=300)