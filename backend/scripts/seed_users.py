import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.auth.service import AuthService
from app.database import connect_to_database


async def seed_users() -> None:
    await connect_to_database()
    service = AuthService()
    seed_data = [
        {"email": "admin@example.com", "password": "Admin@123", "full_name": "Admin User", "role": "admin"},
        {"email": "manager@example.com", "password": "Manager@123", "full_name": "Warehouse Manager", "role": "warehouse_manager"},
        {"email": "analyst@example.com", "password": "Analyst@123", "full_name": "Inventory Analyst", "role": "inventory_analyst"},
        {"email": "operator@example.com", "password": "Operator@123", "full_name": "Warehouse Operator", "role": "warehouse_operator"},
    ]
    for item in seed_data:
        try:
            await service.register_user(email=item["email"], password=item["password"], full_name=item["full_name"], role=item["role"])
        except ValueError:
            continue
    print("Seeded demo users")


if __name__ == "__main__":
    asyncio.run(seed_users())
