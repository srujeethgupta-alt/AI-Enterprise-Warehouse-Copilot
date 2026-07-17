from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import time
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.config import get_backend_root, settings, validate_llm_settings


class GeminiEmbeddings(Embeddings):
    def __init__(self) -> None:
        self.model = settings.gemini_embedding_model
        self.api_key = settings.google_api_key

    def _embed_text(self, text: str) -> list[float]:
        validate_llm_settings()
        model = self.model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
        payload = {"model": f"models/{model}", "content": {"parts": [{"text": text}]}}
        response = self._post_with_retry(url, payload, timeout=30.0)
        response.raise_for_status()
        data = response.json()
        embedding = data.get("embedding") or {}
        if isinstance(embedding, dict) and embedding.get("values"):
            return embedding["values"]
        raise ValueError("Unexpected Gemini embedding response format")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        validate_llm_settings()
        model = self.model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 50):
            batch = texts[start:start + 50]
            requests = [
                {"model": f"models/{model}", "content": {"parts": [{"text": text}]}}
                for text in batch
            ]
            response = self._post_with_retry(url, {"requests": requests}, timeout=60.0)
            response.raise_for_status()
            embeddings = response.json().get("embeddings") or []
            if len(embeddings) != len(batch):
                raise ValueError("Unexpected Gemini batch embedding response format")
            vectors.extend(item.get("values", []) for item in embeddings)
        return vectors

    def _post_with_retry(self, url: str, payload: dict, timeout: float) -> httpx.Response:
        delays = (5, 10, 20, 40, 60)
        for attempt in range(len(delays) + 1):
            response = httpx.post(
                url,
                headers={"x-goog-api-key": self.api_key},
                json=payload,
                timeout=timeout,
            )
            if response.status_code != 429 or attempt == len(delays):
                return response
            delay = delays[attempt]
            print(f"[RAG] Gemini rate limit reached; retrying in {delay} seconds.")
            time.sleep(delay)
        return response

    def embed_query(self, text: str) -> list[float]:
        return self._embed_text(text)


class VectorStoreService:
    def __init__(self) -> None:
        configured_path = Path(settings.chroma_persist_dir)
        self.persist_dir = configured_path if configured_path.is_absolute() else get_backend_root() / str(configured_path).removeprefix("./")
        self.persist_dir = self.persist_dir.resolve()
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.embeddings = GeminiEmbeddings()
        self.collection_name = "warehouse_documents"

    def get_store(self) -> Chroma:
        return Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.persist_dir),
        )

    def add_documents(self, documents: list[Document]) -> None:
        if not documents:
            return
        store = self.get_store()
        ids = [str(document.metadata["chunk_id"]) for document in documents]
        store.add_documents(documents, ids=ids)
        try:
            store.persist()
        except AttributeError:
            # Newer langchain-chroma releases persist changes automatically.
            pass

    def similarity_search(self, query: str, k: int | None = None) -> list[Document]:
        k = settings.default_top_k if k is None else min(max(1, k), settings.max_top_k)
        store = self.get_store()
        return store.similarity_search(query, k=k)

    def delete_document(self, document_id: str) -> None:
        store = self.get_store()
        store.delete(where={"document_id": document_id})

    def reset_collection(self) -> None:
        import chromadb
        client = chromadb.PersistentClient(path=str(self.persist_dir))
        try:
            client.delete_collection(self.collection_name)
        except Exception:
            pass
