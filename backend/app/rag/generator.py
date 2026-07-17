from __future__ import annotations

import httpx
import time

from app.config import settings, validate_llm_settings
from app.rag.prompts import RAG_PROMPT_TEMPLATE


class RAGGenerator:
    def build_prompt(self, context: str, question: str) -> str:
        return RAG_PROMPT_TEMPLATE.format(context=context, question=question)

    def generate_answer(self, question: str, retrieved_docs: list[dict]) -> dict[str, object]:
        citations = []
        citation_keys = set()
        retrieved_chunks = []
        context_parts = []

        for idx, doc in enumerate(retrieved_docs, start=1):
            metadata = doc.get("metadata", {})
            chunk_text = doc.get("page_content", "")
            retrieved_chunks.append({
                "chunk_id": metadata.get("chunk_id", f"chunk-{idx}"),
                "filename": metadata.get("filename", "unknown.pdf"),
                "page_number": metadata.get("page_number", 1),
                "preview": chunk_text[:250],
                "metadata": metadata,
            })
            context_parts.append(f"[{idx}] {chunk_text}")
            citation = {
                "document": metadata.get("filename", "unknown.pdf"),
                "page": metadata.get("page_number", 1),
                "chunk_id": metadata.get("chunk_id", f"chunk-{idx}"),
            }
            key = (citation["document"], citation["page"])
            if key not in citation_keys:
                citation_keys.add(key)
                citations.append(citation)

        if not retrieved_docs:
            return {
                "answer": "I could not find this information in the uploaded warehouse documents.",
                "citations": [],
                "retrieved_chunks": [],
            }

        context = "\n\n".join(context_parts)
        prompt = self.build_prompt(context, question)
        validate_llm_settings()
        model = settings.gemini_chat_model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 700},
            }
        response = None
        for attempt, delay in enumerate((5, 10, 20, 40)):
            response = httpx.post(url, headers={"x-goog-api-key": settings.google_api_key}, json=payload, timeout=60.0)
            if response.status_code not in {429, 503}:
                break
            print(f"[RAG] Gemini generation is busy; retrying in {delay} seconds.")
            time.sleep(delay)
        if response is None:
            raise RuntimeError("Gemini generation request could not be started.")
        response.raise_for_status()
        payload = response.json()
        candidates = payload.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        answer = "".join(part.get("text", "") for part in parts if not part.get("thought")).strip()
        if not answer:
            answer = "I could not find this information in the uploaded warehouse documents."
        return {
            "answer": answer,
            "citations": citations,
            "retrieved_chunks": retrieved_chunks,
        }
