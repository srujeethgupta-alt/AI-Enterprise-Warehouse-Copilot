from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import settings, validate_llm_settings
from app.database import get_collection
from app.rag.vector_store import VectorStoreService


class DocumentIngestionService:
    def __init__(self) -> None:
        self.vector_store = VectorStoreService()
        self.documents_collection = get_collection("documents")
        self.chunks_collection = get_collection("document_chunks")

    MODULES = {
        "receiving_standard_operating_procedure.pdf": "receiving",
        "inventory_control_standard_operating_procedure.pdf": "inventory",
        "picking_and_packing_standard_operating_procedure.pdf": "picking_packing",
        "shipping_and_dispatch_standard_operating_procedure.pdf": "shipping",
        "returns_management_standard_operating_procedure.pdf": "returns",
        "warehouse_exception_handling_guide.pdf": "exception_handling",
        "labor_management_and_task_assignment_sop.pdf": "labor",
        "wms_security_and_role_access_guide.pdf": "security",
        "warehouse_management_system_overview_guide.pdf": "wms_overview",
    }

    def _read_pdf_pages(self, pdf_path: Path) -> list[tuple[int, str]]:
        reader = PdfReader(str(pdf_path))
        pages: list[tuple[int, str]] = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append((page_number, text))
        return pages

    def index_pdf(self, pdf_path: Path, force: bool = False) -> dict[str, Any]:
        file_name = pdf_path.name
        existing_doc = self.documents_collection.find_one({"document_id": file_name})
        if existing_doc and not force:
            print(f"[RAG] Skipping already indexed document: {file_name}")
            return {
                "document_id": file_name,
                "filename": file_name,
                "chunk_count": existing_doc.get("chunk_count", 0),
                "status": "already_indexed",
            }

        pages = self._read_pdf_pages(pdf_path)
        splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
        chunks: list[Document] = []
        module = self.MODULES.get(file_name, "warehouse_sop")
        chunk_index = 0
        for page_number, page_text in pages:
            for chunk_text in splitter.split_text(page_text):
                chunk_id = f"{file_name}-{chunk_index}"
                chunks.append(Document(page_content=chunk_text, metadata={
                    "document_id": file_name,
                    "filename": file_name,
                    "page_number": page_number,
                    "chunk_id": chunk_id,
                    "chunk_index": chunk_index,
                    "module": module,
                    "access_level": "warehouse_operator",
                    "text_preview": chunk_text[:120],
                }))
                chunk_index += 1
        print(f"[RAG] Document '{file_name}' will embed {len(chunks)} chunks.")

        if not chunks:
            print(f"[RAG] No text extracted from {file_name}, skipping indexing.")
            return {"document_id": file_name, "filename": file_name, "chunk_count": 0, "status": "no_text"}

        documents = chunks

        if settings.enable_embedding_cache and not force:
            existing_chunk_ids = {
                item.get("chunk_id")
                for item in self.chunks_collection.find({"document_id": file_name})
            }
            if existing_chunk_ids:
                documents = [
                    doc for doc in documents if doc.metadata["chunk_id"] not in existing_chunk_ids
                ]
                print(
                    f"[RAG] {len(existing_chunk_ids)} cached chunks found for {file_name},"
                    f" {len(documents)} new chunks remain to embed."
                )

        if not documents:
            print(f"[RAG] No new chunks to embed for {file_name}.")
            return {
                "document_id": file_name,
                "filename": file_name,
                "chunk_count": len(chunks),
                "status": "already_cached",
            }

        validate_llm_settings()
        if force:
            self.vector_store.delete_document(file_name)
            self.chunks_collection.delete_many({"document_id": file_name})
            self.documents_collection.delete_many({"document_id": file_name})
        self.vector_store.add_documents(documents)

        indexed_at = __import__("datetime").datetime.utcnow().isoformat() + "Z"
        self.documents_collection.insert_one({
            "document_id": file_name,
            "filename": file_name,
            "module": module,
            "status": "indexed",
            "chunk_count": len(chunks),
            "indexed_at": indexed_at,
        })
        for document in documents:
            self.chunks_collection.insert_one({
                "document_id": document.metadata["document_id"],
                "filename": document.metadata["filename"],
                "chunk_id": document.metadata["chunk_id"],
                "text": document.page_content,
                "metadata": document.metadata,
                "indexed_at": indexed_at,
            })
        return {"document_id": file_name, "filename": file_name, "chunk_count": len(chunks), "status": "indexed"}

    def index_existing_documents(
        self,
        data_dir: Path | None = None,
        filename: str | None = None,
        all_files: bool = False,
        force: bool = False,
    ) -> list[dict[str, Any]]:
        base_dir = data_dir or Path(__file__).resolve().parents[3] / "Data" / "documents"
        if not base_dir.exists():
            base_dir = Path(__file__).resolve().parents[2] / "Data" / "documents"
        results: list[dict[str, Any]] = []
        if not base_dir.exists():
            return results

        pdf_paths = sorted(base_dir.glob("*.pdf"))
        if filename:
            target = base_dir / filename
            if not target.exists():
                return [{"filename": filename, "status": "not_found"}]
            pdf_paths = [target]
        elif not all_files:
            if not pdf_paths:
                return []
            pdf_paths = [pdf_paths[0]]
            print("[RAG] No file specified. Indexing only the first available document by default.")

        if all_files and force:
            self.vector_store.reset_collection()

        for pdf_path in pdf_paths:
            results.append(self.index_pdf(pdf_path, force=force))
        return results
