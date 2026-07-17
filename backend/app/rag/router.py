from __future__ import annotations

from app.rag.generator import RAGGenerator
from app.rag.ingestion import DocumentIngestionService
from app.rag.retriever import RAGRetriever


class RAGRouter:
    def __init__(self) -> None:
        self.ingestion_service = DocumentIngestionService()
        self.retriever = RAGRetriever()
        self.generator = RAGGenerator()

    def ingest_documents(
        self,
        data_dir=None,
        filename: str | None = None,
        all_files: bool = False,
        force: bool = False,
    ) -> list[dict]:
        return self.ingestion_service.index_existing_documents(
            data_dir=data_dir,
            filename=filename,
            all_files=all_files,
            force=force,
        )

    def retrieve(self, question: str, top_k: int | None = None) -> list[dict]:
        docs = self.retriever.retrieve(question, top_k=top_k)
        return [
            {"page_content": doc.page_content, "metadata": doc.metadata}
            for doc in docs
        ]

    def generate(self, question: str, retrieved: list[dict]) -> dict[str, object]:
        return self.generator.generate_answer(question, retrieved)

    def query(self, question: str, top_k: int | None = None) -> dict[str, object]:
        return self.generate(question, self.retrieve(question, top_k=top_k))
