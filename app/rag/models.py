from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    k: int = Field(default=6, ge=1, le=8)

class Source(BaseModel):
    n: int
    title: str
    heading: str
    url: str
    distance: float

class AskResponse(BaseModel):
    outcome: str
    answer: str
    sources: list[Source] = []
    best_distance: float | None = None
    tokens: int = 0
    warnings: list[str] = []
    retrieved: list[str] = []