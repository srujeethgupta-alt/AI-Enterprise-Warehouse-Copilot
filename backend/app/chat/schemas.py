from pydantic import BaseModel, Field


class ChatQueryRequest(BaseModel):
    question: str
    chat_id: str | None = None
    top_k: int | None = None
    limit: int = Field(default=10, ge=1, le=50)


class ChatQueryResponse(BaseModel):
    answer: str
    route_used: str
    data: list[dict]
    citations: list[dict]
    retrieved_chunks: list[dict]
    chat_id: str
