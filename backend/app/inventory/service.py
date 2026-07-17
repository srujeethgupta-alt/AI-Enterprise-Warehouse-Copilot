import csv
import os
from pathlib import Path
from typing import Any

from app.database import get_collection


class InventoryService:
    def __init__(self) -> None:
        self.collection = get_collection("inventory")

    @staticmethod
    def _clean(item: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in item.items() if key != "_id"}

    def seed_from_csv(self, csv_path: str | os.PathLike[str]) -> int:
        path = Path(csv_path)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        normalized_rows = []
        for row in rows:
            normalized = {
                "sku": row.get("sku", ""),
                "item_name": row.get("item_name", ""),
                "category": row.get("category", ""),
                "warehouse_code": row.get("warehouse_code", ""),
                "warehouse_name": row.get("warehouse_name", ""),
                "zone": row.get("zone", ""),
                "aisle": row.get("aisle", ""),
                "rack": row.get("rack", ""),
                "bin": row.get("bin", ""),
                "location_code": row.get("location_code", ""),
                "available_qty": int(row.get("available_qty", 0)),
                "reserved_qty": int(row.get("reserved_qty", 0)),
                "on_hand_qty": int(row.get("on_hand_qty", 0)),
                "reorder_point": int(row.get("reorder_point", 0)),
                "min_stock": int(row.get("min_stock", 0)),
                "max_stock": int(row.get("max_stock", 0)),
                "avg_daily_demand": int(row.get("avg_daily_demand", 0)),
                "lead_time_days": int(row.get("lead_time_days", 0)),
                "safety_stock": int(row.get("safety_stock", 0)),
                "recommended_order_qty": int(row.get("recommended_order_qty", 0)),
                "stockout_risk": row.get("stockout_risk", ""),
                "supplier": row.get("supplier", ""),
                "status": row.get("status", ""),
                "temperature_class": row.get("temperature_class", ""),
                "handling_type": row.get("handling_type", ""),
                "last_updated": row.get("last_updated", ""),
            }
            normalized_rows.append(normalized)
        self.collection.delete_many({})
        if normalized_rows:
            self.collection.insert_many(normalized_rows)
        return len(normalized_rows)

    def list_items(self, warehouse_code: str | None = None) -> list[dict[str, Any]]:
        items = self.collection.find({})
        if warehouse_code:
            items = [item for item in items if item.get("warehouse_code") == warehouse_code]
        return [self._clean(item) for item in items]

    def get_item(self, sku: str) -> dict[str, Any] | None:
        item = self.collection.find_one({"sku": sku})
        return self._clean(item) if item else None

    def find_by_sku(self, sku: str) -> list[dict[str, Any]]:
        return [self._clean(item) for item in self.collection.find({"sku": sku.upper()})]

    def get_low_stock(self, warehouse_code: str | None = None) -> list[dict[str, Any]]:
        items = self.collection.find({})
        low_stock = [
            item for item in items
            if item.get("available_qty", 0) <= item.get("reorder_point", 0)
        ]
        if warehouse_code:
            low_stock = [item for item in low_stock if item.get("warehouse_code") == warehouse_code]
        risk_order = {"high": 0, "medium": 1, "low": 2}
        low_stock.sort(key=lambda item: (
            risk_order.get(str(item.get("stockout_risk", "")).lower(), 3),
            item.get("available_qty", 0),
        ))
        return [self._clean(item) for item in low_stock]

    def get_location_items(self, location_code: str) -> list[dict[str, Any]]:
        items = self.collection.find({})
        return [self._clean(item) for item in items if item.get("location_code") == location_code]

    def get_replenishment_suggestions(self, warehouse_code: str | None = None) -> list[dict[str, Any]]:
        items = self.list_items(warehouse_code)
        suggestions = []
        for item in items:
            if item.get("available_qty", 0) <= item.get("reorder_point", 0):
                recommended = max(0, item.get("avg_daily_demand", 0) * item.get("lead_time_days", 0) + item.get("safety_stock", 0) - item.get("available_qty", 0))
                suggestions.append({
                    **item,
                    "recommended_order_qty": recommended,
                    "reason": "Available quantity is below reorder point.",
                })
        suggestions.sort(key=lambda item: item.get("recommended_order_qty", 0), reverse=True)
        return suggestions
