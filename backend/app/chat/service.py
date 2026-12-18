from __future__ import annotations

import re
import json
from uuid import uuid4
from collections import Counter
from collections.abc import Iterator

from app.config import settings
from app.database import get_collection
from app.inventory.service import InventoryService


class ChatService:
    SKU_PATTERN = re.compile(r"\bSKU-\d+\b", re.IGNORECASE)
    WAREHOUSE_PATTERN = re.compile(r"\bWH-0[123]\b", re.IGNORECASE)
    LOW_STOCK_TERMS = (
        "low stock", "low-stock", "below reorder", "below the reorder", "stockout",
        "stockout risk", "high stockout risk",
    )
    REPLENISHMENT_TERMS = (
        "replenishment", "replenish", "reorder", "recommended order", "reorder quantity",
        "need to order", "need to be ordered", "purchase recommendation", "order recommendations",
    )
    INVENTORY_TERMS = (
        "inventory", "stock", "quantity", "available quantity", "reserved quantity", "on hand",
        "warehouse", "located", "location", "where is", "status of sku", "inventory details",
    )
    PROCESS_TERMS = (
        "what should", "how do i handle", "what is the process", "what does the sop",
        "what is the rule", " rule", "damaged goods", "barcode scan", "shipment delayed",
        "item not found", "policy", "procedure", "sop", "receiving exception",
        "picking exception", "returns process", "upload permission", "role access",
    )
    DEFINITION_TERMS = ("what is the difference", "difference between", "what does", "define", "definition")
    DATA_INTENT_TERMS = (
        "inventory details", "available quantity", "reserved quantity", "on hand", "stock level",
        "located", "location", "where is", "status of sku",
    )

    def __init__(self) -> None:
        self.inventory = InventoryService()
        self.messages = get_collection("chat_messages")

    @staticmethod
    def _risk_filter(text: str) -> str | None:
        if re.search(r"\b(immediate|urgent) (replenishment|reordering|restocking)\b", text):
            return "Critical"
        if re.search(r"\b(stock|inventory|products?|items?|skus?|warehouses?|risk level)\b", text):
            if re.search(r"\bat[ -]risk\b", text):
                return "At Risk"
            for level in ("Critical", "Healthy", "Unknown"):
                if re.search(rf"\b{level.lower()}\b", text):
                    return level
        return None

    def classify(self, question: str) -> str:
        text = question.lower()
        has_low = any(term in text for term in self.LOW_STOCK_TERMS)
        has_replenishment = any(term in text for term in self.REPLENISHMENT_TERMS)
        has_process = any(term in text for term in self.PROCESS_TERMS)
        has_inventory = bool(self.SKU_PATTERN.search(question)) or any(term in text for term in self.INVENTORY_TERMS)
        is_definition = any(term in text for term in self.DEFINITION_TERMS)
        has_data_intent = (
            bool(self.SKU_PATTERN.search(question))
            or has_low
            or has_replenishment
            or any(term in text for term in self.DATA_INTENT_TERMS)
        )

        if is_definition and any(term in text for term in ("available quantity", "reserved quantity", "on hand", "reorder point")):
            return "document_rag"

        if has_data_intent and has_process:
            return "hybrid"
        if not has_process and not is_definition and self._risk_filter(text):
            return "replenishment" if has_replenishment else "inventory_lookup"
        if self.SKU_PATTERN.search(question):
            return "inventory_lookup"
        if has_low:
            return "low_stock"
        if has_replenishment:
            return "replenishment"
        if has_process:
            return "document_rag"
        if has_inventory or self.WAREHOUSE_PATTERN.search(question):
            return "inventory_lookup"
        return "document_rag"

    def _warehouse(self, question: str) -> str | None:
        match = self.WAREHOUSE_PATTERN.search(question)
        return match.group(0).upper() if match else None

    def _inventory_data(self, route: str, question: str, limit: int) -> list[dict]:
        warehouse = self._warehouse(question)
        sku_match = self.SKU_PATTERN.search(question)
        text = question.lower()
        level = self._risk_filter(text)
        if sku_match:
            rows = self.inventory.find_by_sku(sku_match.group(0))
        elif level:
            rows = self.inventory.list_items(warehouse)
        elif route == "low_stock":
            rows = self.inventory.get_low_stock(warehouse)
        elif route in {"replenishment", "hybrid"}:
            rows = [row for row in self.inventory.get_replenishment_suggestions(warehouse) if row.get("recommended_order_qty", 0) > 0]
        else:
            rows = self.inventory.list_items(warehouse)
        if level and not sku_match:
            rows = [row for row in rows if row["risk_level"] == level]
            if "warehouse" in text and re.search(r"\b(most|highest|largest)\b", text):
                counts = Counter(row["warehouse_code"] for row in rows if row.get("warehouse_code"))
                highest = max(counts.values(), default=0)
                return [{"warehouse_code": code, "risk_level": level, "product_count": highest}
                        for code in sorted(counts) if counts[code] == highest]
            if level in ("Critical", "At Risk"):
                rows.sort(key=lambda row: row["available_qty"] / row["reorder_point"])
        fields = (
            "sku", "item_name", "warehouse_code", "risk_level", "location_code", "warehouse_name",
            "available_qty", "reorder_point", "reserved_qty", "on_hand_qty", "stockout_risk",
            "recommended_order_qty", "status",
        )
        return [{field: row.get(field) for field in fields} for row in rows[:limit]]

    def _inventory_answer(self, route: str, data: list[dict]) -> str:
        if not data:
            return "No matching records were found in the structured inventory data."
        if "product_count" in data[0]:
            codes = ", ".join(row["warehouse_code"] for row in data)
            count, level = data[0]["product_count"], data[0]["risk_level"]
            if len(data) > 1:
                return f"{codes} are tied for the most {level} products with {count} each."
            return f"{codes} has the most {level} products ({count})."
        labels = {"inventory_lookup": "inventory", "low_stock": "low-stock", "replenishment": "replenishment"}
        lines = [f"Showing {len(data)} matching {labels.get(route, route)} record(s)."]
        for row in data:
            lines.append(
                f"- {row['sku']} — {row['item_name']}; {row['warehouse_code']} / {row['location_code']}; "
                f"available {row['available_qty']}, reorder point {row['reorder_point']}, "
                f"inventory risk {row['risk_level']}, recommended order {row['recommended_order_qty']}, "
                f"stockout risk {row['stockout_risk']}."
            )
        return "\n".join(lines)

    @staticmethod
    def _rag_router():
        # Structured inventory questions need neither retrieval nor generation.
        from app.rag.router import RAGRouter
        return RAGRouter()

    def query(
        self,
        question: str,
        chat_id: str | None = None,
        top_k: int | None = None,
        limit: int = 10,
    ) -> dict[str, object]:
        route = self.classify(question)
        actual_chat_id = chat_id or str(uuid4())
        top_k = settings.default_top_k if top_k is None else min(max(1, top_k), settings.max_top_k)
        limit = min(max(1, limit), 50)
        if route == "document_rag":
            rag = self._rag_router().query(question, top_k=top_k)
            result = {**rag, "route_used": route, "data": [], "chat_id": actual_chat_id}
            self._save(actual_chat_id, question, result)
            return result

        data = self._inventory_data(route, question, limit)
        if route != "hybrid":
            result = {
                "answer": self._inventory_answer(route, data), "route_used": route, "data": data,
                "citations": [], "retrieved_chunks": [], "chat_id": actual_chat_id,
            }
            self._save(actual_chat_id, question, result)
            return result

        rag = self._rag_router().query(question, top_k=top_k)
        result = {
            "answer": self._inventory_answer("replenishment", data) + "\n\nSOP context:\n" + str(rag["answer"]),
            "route_used": route, "data": data, "citations": rag["citations"],
            "retrieved_chunks": rag["retrieved_chunks"], "chat_id": actual_chat_id,
        }
        self._save(actual_chat_id, question, result)
        return result

    def _save(self, chat_id: str, question: str, result: dict[str, object]) -> None:
        from app.common.utils import utc_now
        self.messages.insert_one({
            "chat_id": chat_id, "question": question, "answer": result.get("answer"),
            "route_used": result.get("route_used"), "citations": result.get("citations", []),
            "created_at": utc_now().isoformat(),
        })

    @staticmethod
    def _sse(event: str, payload: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    @staticmethod
    def _answer_chunks(answer: str, size: int = 140) -> Iterator[str]:
        remaining = answer.strip()
        while remaining:
            if len(remaining) <= size:
                yield remaining
                break
            split_at = remaining.rfind(" ", 0, size + 1)
            if split_at < size // 2:
                split_at = size
            yield remaining[:split_at]
            remaining = remaining[split_at:].lstrip()

    def stream_events(
        self,
        question: str,
        chat_id: str | None = None,
        top_k: int | None = None,
        limit: int = 10,
    ) -> Iterator[str]:
        actual_chat_id = chat_id or str(uuid4())
        try:
            route = self.classify(question)
            top_k = settings.default_top_k if top_k is None else min(max(1, top_k), settings.max_top_k)
            limit = min(max(1, limit), 50)
            yield self._sse("route", {"route_used": route})

            if route in {"inventory_lookup", "low_stock", "replenishment"}:
                data = self._inventory_data(route, question, limit)
                yield self._sse("data", {"data": data, "count": len(data)})
                answer = self._inventory_answer(route, data)
                result = {
                    "answer": answer, "route_used": route, "data": data,
                    "citations": [], "retrieved_chunks": [], "chat_id": actual_chat_id,
                }
            else:
                data = self._inventory_data(route, question, limit) if route == "hybrid" else []
                if data:
                    yield self._sse("data", {"data": data, "count": len(data)})
                rag_router = self._rag_router()
                retrieved = rag_router.retrieve(question, top_k=top_k)
                documents = sorted({
                    item.get("metadata", {}).get("filename", "")
                    for item in retrieved
                    if item.get("metadata", {}).get("filename")
                })
                yield self._sse("retrieval", {
                    "retrieved_count": len(retrieved),
                    "documents": documents,
                })
                rag = rag_router.generate(question, retrieved)
                answer = str(rag["answer"])
                if route == "hybrid":
                    answer = self._inventory_answer("replenishment", data) + "\n\nSOP context:\n" + answer
                result = {
                    "answer": answer, "route_used": route, "data": data,
                    "citations": rag["citations"], "retrieved_chunks": rag["retrieved_chunks"],
                    "chat_id": actual_chat_id,
                }

            for content in self._answer_chunks(str(result["answer"])):
                yield self._sse("message", {"content": content})
            if result["citations"]:
                yield self._sse("citations", {"citations": result["citations"]})
            self._save(actual_chat_id, question, result)
            yield self._sse("done", {"chat_id": actual_chat_id, "status": "completed"})
        except Exception as exc:
            yield self._sse("error", {"message": str(exc)})
            yield self._sse("done", {"chat_id": actual_chat_id, "status": "failed"})
