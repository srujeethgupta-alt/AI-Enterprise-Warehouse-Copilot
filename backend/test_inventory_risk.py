import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.security import create_access_token
from app.chat.routes import router as chat_router
from app.chat.service import ChatService
from app.database import DatabaseManager
from app.inventory.routes import router as inventory_router
from app.inventory.service import InventoryService, risk_level


class InventoryRiskTests(unittest.TestCase):
    def test_thresholds(self):
        for stock, reorder, expected in [
            (0, 10, "Critical"), (5, 10, "Critical"), (5.01, 10, "At Risk"),
            (5, 9, "At Risk"), (10, 10, "At Risk"), (11, 10, "Healthy"),
        ]:
            with self.subTest(stock=stock, reorder=reorder):
                self.assertEqual(risk_level(stock, reorder), expected)

    def test_unknown(self):
        for invalid in (None, 0, -1, "", "invalid", True, float("inf"), float("nan")):
            with self.subTest(reorder=invalid):
                self.assertEqual(risk_level(0, invalid), "Unknown")
        self.assertEqual(risk_level(None, 10), "Unknown")


class RiskApiTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch("app.database.get_backend_root", return_value=Path(folder)))
        db = DatabaseManager()
        self.enterContext(patch("app.database.manager", db))
        self.inventory = InventoryService()
        db.get_collection("users").insert_one({"email": "analyst@example.com"})
        auth = create_access_token("analyst@example.com", "inventory_analyst")
        self.headers = {"Authorization": f"Bearer {auth}"}
        app = FastAPI()
        app.include_router(inventory_router, prefix="/inventory")
        app.include_router(chat_router, prefix="/chat")
        self.client = self.enterContext(TestClient(app))
        self.rag = self.enterContext(patch.object(ChatService, "_rag_router", side_effect=AssertionError))

    def test_invalid_records_are_not_replenishment_candidates(self):
        self.inventory.collection.insert_many([
            {"available_qty": 0}, {"available_qty": 0, "reorder_point": "bad"},
            {"available_qty": 0, "reorder_point": 0}, {"available_qty": 1, "reorder_point": -1},
            {"available_qty": 1, "reorder_point": float("nan")},
        ])
        rows = self.client.get("/inventory").json()
        self.assertEqual([row["risk_level"] for row in rows], ["Unknown"] * 5)
        for path in ("low-stock", "replenishment-suggestions"):
            self.assertEqual(self.client.get("/inventory/" + path).json(), [])

    def test_inventory_and_both_chat_modes_agree(self):
        self.inventory.seed_from_csv(Path(__file__).resolve().parents[1] / "Data/inventory/sample_inventory_500_skus.csv")
        rows = self.client.get("/inventory").json()
        counts = Counter(row["risk_level"] for row in rows)
        self.assertEqual(counts, {"Critical": 54, "At Risk": 39, "Healthy": 407})
        self.assertEqual(len(self.client.get("/inventory/low-stock").json()), 93)
        for question, level in [
            ("Which products have critical stock levels?", "Critical"),
            ("Which warehouse has the most at-risk products?", "At Risk"),
            ("Which products require immediate replenishment?", "Critical"),
        ]:
            with self.subTest(question=question):
                payload = {"question": question, "limit": 1}
                self.assertEqual(self.client.post("/chat/query", json=payload).status_code, 401)
                result = self.client.post("/chat/query", json=payload, headers=self.headers).json()
                data = result["data"]
                if level == "At Risk":
                    self.assertEqual(data, [{"warehouse_code": code, "risk_level": level, "product_count": 16}
                                            for code in ("WH-02", "WH-03")])
                else:
                    self.assertEqual(len(data), 1)
                    self.assertEqual(data[0]["risk_level"], level)
                    self.assertEqual(data[0]["available_qty"], 0)
                self.assertIn(level, result["answer"])
                stream = self.client.post("/chat/stream", json=payload, headers=self.headers)
                events = [json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
                self.assertEqual(events[1]["data"], data)
                self.assertEqual(events[-1]["status"], "completed")
                self.assertIn(level, " ".join(e["content"] for e in events if "content" in e))
        self.rag.assert_not_called()
