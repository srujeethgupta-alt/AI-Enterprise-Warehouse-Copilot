from typing import Any

from app.auth.security import create_access_token, hash_password, verify_password
from app.database import get_collection
from app.common.utils import utc_now


class AuthService:
    def __init__(self) -> None:
        self.collection = get_collection("users")

    async def register_user(self, *, email: str, password: str, full_name: str | None, role: str) -> dict[str, Any]:
        existing = self.collection.find_one({"email": email})
        if existing:
            raise ValueError("User already exists")

        user_doc = {
            "email": email,
            "password_hash": hash_password(password),
            "full_name": full_name,
            "role": role,
            "created_at": utc_now(),
        }
        result = self.collection.insert_one(user_doc)
        inserted_id = getattr(result, "inserted_id", None)
        if inserted_id is None and isinstance(result, dict):
            inserted_id = result.get("inserted_id")
        user_doc["id"] = str(inserted_id or user_doc["email"])
        return user_doc

    async def authenticate_user(self, *, email: str, password: str) -> dict[str, Any] | None:
        user = self.collection.find_one({"email": email})
        if not user or not verify_password(password, user.get("password_hash", "")):
            return None
        return user

    async def create_token(self, user: dict[str, Any]) -> str:
        return create_access_token(user["email"], user.get("role", "warehouse_operator"))

    async def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        return self.collection.find_one({"email": email})
