import json
from pathlib import Path
from typing import Any

from app.config import get_backend_root, settings

try:
    from pymongo import MongoClient
except ImportError:  # pragma: no cover - dependency may be absent during initial install
    MongoClient = None


class MemoryCollection:
    def __init__(self, name: str) -> None:
        self.name = name
        self._items: list[dict[str, Any]] = []
        self._storage_path = get_backend_root() / "storage" / "collections" / f"{name}.json"
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not self._storage_path.exists():
            return
        try:
            with self._storage_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                self._items = data
        except (json.JSONDecodeError, OSError):
            self._items = []

    def _save(self) -> None:
        try:
            with self._storage_path.open("w", encoding="utf-8") as handle:
                json.dump(self._items, handle, indent=2, default=str)
        except (OSError, TypeError):
            pass

    def _matches(self, doc: dict[str, Any], query: dict[str, Any]) -> bool:
        if not query:
            return True
        for key, value in query.items():
            if isinstance(value, dict):
                if not self._matches(doc.get(key, {}), value):
                    return False
            elif doc.get(key) != value:
                return False
        return True

    def find_one(self, query: dict[str, Any] | None = None) -> dict[str, Any] | None:
        query = query or {}
        for item in self._items:
            if self._matches(item, query):
                return item
        return None

    def find(self, query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        query = query or {}
        return [item for item in self._items if self._matches(item, query)]

    def insert_one(self, document: dict[str, Any]) -> dict[str, Any]:
        self._items.append(document)
        self._save()
        return {"inserted_id": document.get("_id") or len(self._items)}

    def insert_many(self, documents: list[dict[str, Any]]) -> dict[str, Any]:
        self._items.extend(documents)
        self._save()
        return {"inserted_ids": [item.get("_id") for item in documents]}

    def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> None:
        for item in self._items:
            if self._matches(item, query):
                item.update(update)
                self._save()
                break

    def delete_one(self, query: dict[str, Any]) -> None:
        for idx, item in enumerate(self._items):
            if self._matches(item, query):
                del self._items[idx]
                self._save()
                break

    def delete_many(self, query: dict[str, Any]) -> None:
        self._items = [item for item in self._items if not self._matches(item, query)]
        self._save()

    def count_documents(self, query: dict[str, Any] | None = None) -> int:
        return len(self.find(query))


class DatabaseManager:
    def __init__(self) -> None:
        self.client = None
        self.db = None
        self.memory_collections: dict[str, MemoryCollection] = {}
        self.connected = False

    async def connect(self) -> None:
        if MongoClient is None:
            self.connected = False
            return
        try:
            self.client = MongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=1000,
            )
            self.client.admin.command("ping")
            self.db = self.client[settings.database_name]
            self.connected = True
        except Exception:
            self.connected = False
            self.db = None
            self.client = None

    def get_collection(self, name: str):
        if self.connected and self.db is not None:
            return self.db[name]
        if name not in self.memory_collections:
            self.memory_collections[name] = MemoryCollection(name)
        return self.memory_collections[name]

    def ensure_storage_dirs(self) -> None:
        backend_root = get_backend_root()
        upload_dir = backend_root / settings.upload_dir.replace("./", "")
        chroma_dir = backend_root / settings.chroma_persist_dir.replace("./", "")
        upload_dir.mkdir(parents=True, exist_ok=True)
        chroma_dir.mkdir(parents=True, exist_ok=True)


manager = DatabaseManager()


async def connect_to_database() -> None:
    await manager.connect()
    manager.ensure_storage_dirs()


def get_database():
    return manager.db


def get_collection(name: str):
    return manager.get_collection(name)
