from fastapi import APIRouter, Body

from app.rag.router import RAGRouter

router = APIRouter()
@router.post("/index-existing")
async def index_existing_documents(
    filename: str | None = Body(default=None),
    all_files: bool | None = Body(default=False),
    force: bool | None = Body(default=False),
) -> dict[str, object]:
    results = RAGRouter().ingest_documents(filename=filename, all_files=bool(all_files), force=bool(force))
    return {"message": "Indexed documents", "results": results}


@router.post("/query")
async def rag_query(payload: dict[str, str] = Body(...)) -> dict[str, object]:
    question = payload.get("question", "")
    return RAGRouter().query(question)
