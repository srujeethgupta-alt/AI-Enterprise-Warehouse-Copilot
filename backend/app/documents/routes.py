from pathlib import Path

from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile

from app.auth.routes import get_current_user
from app.documents.service import DocumentService
from app.rag.router import RAGRouter

router = APIRouter()

def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access is required")
    return user


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), _admin: dict = Depends(require_admin)) -> dict[str, object]:
    try:
        document_service = DocumentService()
        saved = await document_service.save_uploaded_document(file)
        return RAGRouter().ingestion_service.index_pdf(Path(saved["source_path"]))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/index-existing")
async def index_existing_documents(
    filename: str | None = Body(default=None),
    all_files: bool | None = Body(default=False),
    force: bool | None = Body(default=False),
    _admin: dict = Depends(require_admin),
) -> dict[str, object]:
    results = RAGRouter().ingest_documents(
        filename=filename,
        all_files=bool(all_files),
        force=bool(force),
    )
    return {"message": "Indexed documents", "results": results}


@router.get("", response_model=list[dict])
async def list_documents(_user: dict = Depends(get_current_user)) -> list[dict]:
    return DocumentService().list_documents()


@router.get("/{document_id}")
async def get_document(document_id: str, _user: dict = Depends(get_current_user)) -> dict[str, object]:
    document = DocumentService().get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.delete("/{document_id}")
async def delete_document(document_id: str, _admin: dict = Depends(require_admin)) -> dict[str, str]:
    deleted = DocumentService().delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "deleted", "document_id": document_id}
