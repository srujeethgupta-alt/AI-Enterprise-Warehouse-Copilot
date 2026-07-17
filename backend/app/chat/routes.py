from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.chat.schemas import ChatQueryRequest, ChatQueryResponse
from app.chat.service import ChatService
from app.auth.routes import get_current_user
from fastapi import Depends

router = APIRouter()


@router.post("/query", response_model=ChatQueryResponse)
async def query_chat(payload: ChatQueryRequest, _user: dict = Depends(get_current_user)) -> ChatQueryResponse:
    try:
        result = ChatService().query(
            payload.question,
            chat_id=payload.chat_id,
            top_k=payload.top_k,
            limit=payload.limit,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatQueryResponse(
        answer=result["answer"],
        route_used=result["route_used"],
        data=result["data"],
        citations=result["citations"],
        retrieved_chunks=result.get("retrieved_chunks", []),
        chat_id=str(result["chat_id"]),
    )


@router.post("/stream")
async def stream_chat(
    payload: ChatQueryRequest,
    _user: dict = Depends(get_current_user),
) -> StreamingResponse:
    events = ChatService().stream_events(
        payload.question,
        chat_id=payload.chat_id,
        top_k=payload.top_k,
        limit=payload.limit,
    )
    return StreamingResponse(
        events,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history")
async def chat_history() -> list[dict]:
    return []
