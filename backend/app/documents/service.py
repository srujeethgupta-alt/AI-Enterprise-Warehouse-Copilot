from pathlib import Path
from typing import Any

from fastapi import UploadFile

from app.database import get_collection
from app.rag.vector_store import VectorStoreService


class DocumentService:
    def __init__(self) -> None:
        self.documents_collection = get_collection("documents")

    async def save_uploaded_document(self, file: UploadFile) -> dict[str, str]:
        filename = Path(file.filename or "upload.pdf").name
        if Path(filename).suffix.lower() != ".pdf":
            raise ValueError("Only PDF files can be uploaded.")
        storage_path = Path(__file__).resolve().parents[2] / "storage" / "uploads" / filename
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        with storage_path.open("wb") as handle:
            handle.write(await file.read())

        return {
            "document_id": storage_path.name,
            "filename": storage_path.name,
            "status": "uploaded",
            "source_path": str(storage_path),
        }

    def list_documents(self) -> list[dict[str, Any]]:
        docs = self.documents_collection.find({})
        return [
            {
                "document_id": item.get("document_id"),
                "filename": item.get("filename"),
                "module": item.get("module"),
                "chunk_count": item.get("chunk_count"),
                "indexed_at": item.get("indexed_at"),
            }
            for item in docs
        ]

    def get_document(self, document_id: str) -> dict[str, Any] | None:
        document = self.documents_collection.find_one({"document_id": document_id})
        if document:
            document.pop("_id", None)
        return document

    def delete_document(self, document_id: str) -> bool:
        existing = self.documents_collection.find_one({"document_id": document_id})
        if not existing:
            return False
        get_collection("document_chunks").delete_many({"document_id": document_id})
        VectorStoreService().delete_document(document_id)
        self.documents_collection.delete_many({"document_id": document_id})
        return True
