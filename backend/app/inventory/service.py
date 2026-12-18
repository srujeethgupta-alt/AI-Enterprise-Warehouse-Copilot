import csv
import math
import os
from pathlib import Path
from typing import Any

from app.database import get_collection


def _number(value: Any) -> int | float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return value
    return None


def risk_level(available: Any, reorder: Any) -> str:
    if _number(available) is None or _number(reorder) is None or reorder <= 0:
        return "Unknown"
    if available * 2 <= reorder:
        return "Critical"
    return "At Risk" if available <= reorder else "Healthy"


class InventoryService:
    def __init__(self) -> None:
        self.collection = get_collection("inventory")

    @staticmethod
    def _clean(item: dict[str, Any]) -> dict[str, Any]:
        row = {key: value for key, value in item.items() if key != "_id"}
        row["available_qty"] = _number(item.get("available_qty"))
        row["reorder_point"] = _number(item.get("reorder_point"))
        row["risk_level"] = risk_level(row["available_qty"], row["reorder_point"])
        return row

    def seed_from_csv(self, csv_path: str | os.PathLike[str]) -> int:
        path = Path(csv_path)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        normalized_rows = []
        for row in rows:
            try:
                reorder = int(row.get("reorder_point"))
            except (TypeError, ValueError):
                reorder = None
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
                "reorder_point": reorder,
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
        low_stock = [
            item for item in self.list_items(warehouse_code)
            if item["risk_level"] in ("Critical", "At Risk")
        ]
        risk_order = {"high": 0, "medium": 1, "low": 2}
        low_stock.sort(key=lambda item: (
            risk_order.get(str(item.get("stockout_risk", "")).lower(), 3),
            item.get("available_qty", 0),
        ))
        return low_stock

    def get_location_items(self, location_code: str) -> list[dict[str, Any]]:
        items = self.collection.find({})
        return [self._clean(item) for item in items if item.get("location_code") == location_code]

    def get_replenishment_suggestions(self, warehouse_code: str | None = None) -> list[dict[str, Any]]:
        items = self.list_items(warehouse_code)
        suggestions = []
        for item in items:
            if item["risk_level"] in ("Critical", "At Risk"):
                recommended = max(0, item.get("avg_daily_demand", 0) * item.get("lead_time_days", 0) + item.get("safety_stock", 0) - item.get("available_qty", 0))
                suggestions.append({
                    **item,
                    "recommended_order_qty": recommended,
                    "reason": "Available quantity is below reorder point.",
                })
        suggestions.sort(key=lambda item: item.get("recommended_order_qty", 0), reverse=True)
        return suggestions
