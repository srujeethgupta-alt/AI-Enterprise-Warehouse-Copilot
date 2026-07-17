from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.config import get_backend_root, settings, validate_llm_settings
from app.database import get_collection
from app.rag.generator import RAGGenerator
from app.rag.vector_store import VectorStoreService


class EvaluationService:
    MODULE_ALIASES = {"picking": "picking_packing", "packing": "picking_packing"}

    def __init__(self) -> None:
        self.backend_root = get_backend_root()
        self.dataset_path = self.backend_root.parent / "Data" / "evaluation" / "rag_test_queries_60.csv"
        self.reports_dir = self.backend_root / "reports"
        self.results_collection = get_collection("evaluation_results")
        self.cache_collection = get_collection("embedding_cache")
        self.vector_store = VectorStoreService()

    def _load_rows(self) -> list[dict[str, str]]:
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Evaluation CSV not found: {self.dataset_path}")
        with self.dataset_path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def _cache_key(self, query: str) -> str:
        raw = f"{settings.gemini_embedding_model}\0{query}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _get_query_embeddings(self, rows: list[dict[str, str]]) -> list[list[float]]:
        vectors: list[list[float] | None] = [None] * len(rows)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        for index, row in enumerate(rows):
            query = (row.get("query") or "").strip()
            cached = self.cache_collection.find_one({"cache_key": self._cache_key(query)})
            if cached and cached.get("embedding"):
                vectors[index] = cached["embedding"]
            else:
                missing_indices.append(index)
                missing_texts.append(query)

        if missing_texts:
            validate_llm_settings()
            print(f"[Evaluation] Embedding {len(missing_texts)} uncached evaluation queries.")
            new_vectors = self.vector_store.embeddings.embed_documents(missing_texts)
            for index, query, vector in zip(missing_indices, missing_texts, new_vectors):
                vectors[index] = vector
                self.cache_collection.insert_one({
                    "cache_key": self._cache_key(query),
                    "model": settings.gemini_embedding_model,
                    "query": query,
                    "embedding": vector,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                })
        else:
            print("[Evaluation] Reusing cached embeddings for all evaluation queries.")
        return [vector or [] for vector in vectors]

    @classmethod
    def _normalize_module(cls, module: str) -> str:
        value = module.strip().lower()
        return cls.MODULE_ALIASES.get(value, value)

    def _save_reports(self, result: dict[str, Any]) -> tuple[Path, Path]:
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        json_path = self.reports_dir / "rag_evaluation_latest.json"
        csv_path = self.reports_dir / "rag_evaluation_latest.csv"
        with json_path.open("w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, ensure_ascii=False)

        fields = [
            "query_id", "query", "expected_document", "expected_module",
            "retrieved_documents", "retrieved_modules", "retrieved_pages",
            "retrieved_chunk_ids", "top_1_match", "top_3_match",
            "module_top_3_match", "retrieval_time_ms", "status", "error",
        ]
        with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for item in result["per_query_results"]:
                row = {key: item.get(key, "") for key in fields}
                for key in ("retrieved_documents", "retrieved_modules", "retrieved_pages", "retrieved_chunk_ids"):
                    row[key] = json.dumps(row[key], ensure_ascii=False)
                writer.writerow(row)
        return json_path, csv_path

    def run(self, top_k: int = 3, save_results: bool = True, with_generation: bool = False) -> dict[str, Any]:
        top_k = min(max(1, top_k), settings.max_top_k)
        rows = self._load_rows()
        store = self.vector_store.get_store()
        if store._collection.count() == 0:
            raise RuntimeError("ChromaDB has no indexed vectors. Index warehouse documents first.")
        if not get_collection("documents").find_one({"status": "indexed"}):
            raise RuntimeError("No indexed document metadata found. Index warehouse documents first.")

        embeddings = self._get_query_embeddings(rows)
        generator = RAGGenerator() if with_generation else None
        per_query_results: list[dict[str, Any]] = []
        top_1_correct = top_3_correct = module_correct = failed_queries = 0
        retrieval_times: list[float] = []

        for row, embedding in zip(rows, embeddings):
            query_id = (row.get("query_id") or "").strip()
            query = (row.get("query") or "").strip()
            expected_document = (row.get("expected_document") or "").strip()
            expected_module = (row.get("expected_module") or "").strip()
            item: dict[str, Any] = {
                "query_id": query_id,
                "query": query,
                "expected_document": expected_document,
                "expected_module": expected_module,
                "retrieved_documents": [],
                "retrieved_modules": [],
                "retrieved_pages": [],
                "retrieved_chunk_ids": [],
                "top_1_match": False,
                "top_3_match": False,
                "module_top_3_match": False,
                "retrieval_time_ms": 0.0,
                "status": "pass",
                "error": None,
            }
            try:
                if not query:
                    raise ValueError("Query is missing")
                if not expected_document:
                    raise ValueError("expected_document is missing")
                started = time.perf_counter()
                search = store._collection.query(
                    query_embeddings=[embedding],
                    n_results=top_k,
                    include=["documents", "metadatas", "distances"],
                )
                elapsed_ms = (time.perf_counter() - started) * 1000
                metadata = (search.get("metadatas") or [[]])[0]
                documents = (search.get("documents") or [[]])[0]
                item["retrieval_time_ms"] = round(elapsed_ms, 3)
                retrieval_times.append(elapsed_ms)
                item["retrieved_documents"] = [meta.get("filename", "") for meta in metadata]
                item["retrieved_modules"] = [meta.get("module", "") for meta in metadata]
                item["retrieved_pages"] = [meta.get("page_number") for meta in metadata]
                item["retrieved_chunk_ids"] = [meta.get("chunk_id", "") for meta in metadata]
                item["top_1_match"] = bool(item["retrieved_documents"] and item["retrieved_documents"][0] == expected_document)
                item["top_3_match"] = expected_document in item["retrieved_documents"][:3]
                normalized_expected = self._normalize_module(expected_module)
                normalized_retrieved = [self._normalize_module(value) for value in item["retrieved_modules"][:3]]
                item["module_top_3_match"] = normalized_expected in normalized_retrieved
                top_1_correct += int(item["top_1_match"])
                top_3_correct += int(item["top_3_match"])
                module_correct += int(item["module_top_3_match"])

                if generator is not None:
                    retrieved = [
                        {"page_content": text, "metadata": meta}
                        for text, meta in zip(documents, metadata)
                    ]
                    item["generated_answer"] = generator.generate_answer(query, retrieved)["answer"]
            except Exception as exc:
                failed_queries += 1
                item["status"] = "failed"
                item["error"] = str(exc)
            per_query_results.append(item)

        evaluated_count = len(rows)
        denominator = max(1, evaluated_count)
        result: dict[str, Any] = {
            "evaluation_id": str(uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "mode": "retrieval_and_generation" if with_generation else "retrieval_only",
            "top_k": top_k,
            "total_queries": evaluated_count,
            "top_1_correct": top_1_correct,
            "top_3_correct": top_3_correct,
            "top_1_accuracy": round(top_1_correct / denominator, 4),
            "top_3_accuracy": round(top_3_correct / denominator, 4),
            "module_top_3_accuracy": round(module_correct / denominator, 4),
            "average_retrieval_time_ms": round(sum(retrieval_times) / max(1, len(retrieval_times)), 3),
            "failed_queries": failed_queries,
            "results_saved": save_results,
            "per_query_results": per_query_results,
        }
        if save_results:
            json_path, csv_path = self._save_reports(result)
            result["json_report_path"] = str(json_path)
            result["csv_report_path"] = str(csv_path)
            self.results_collection.insert_one(result.copy())
        return result

    def recent_results(self, limit: int = 10) -> list[dict[str, Any]]:
        cursor = self.results_collection.find({}, {"_id": 0, "per_query_results": 0}).sort("created_at", -1).limit(limit)
        return list(cursor)

    def get_result(self, evaluation_id: str) -> dict[str, Any] | None:
        return self.results_collection.find_one({"evaluation_id": evaluation_id}, {"_id": 0})
