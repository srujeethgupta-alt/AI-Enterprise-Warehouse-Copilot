import re
from collections import Counter

from app.database import get_collection
from app.rag.vector_store import VectorStoreService


class RAGRetriever:
    def __init__(self) -> None:
        self.vector_store = VectorStoreService()
        self.chunks_collection = get_collection("document_chunks")

    def _normalize(self, text: str) -> list[str]:
        return [token for token in re.sub(r"[^a-z0-9]+", " ", text.lower()).split() if token]

    def retrieve(self, query: str, top_k: int | None = None) -> list:
        if not query.strip():
            return []
        return self.vector_store.similarity_search(query, k=top_k)
