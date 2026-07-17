import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.inventory.service import InventoryService
from app.database import connect_to_database


async def main() -> None:
    await connect_to_database()
    csv_path = Path(__file__).resolve().parents[2] / "Data" / "inventory" / "sample_inventory_500_skus.csv"
    service = InventoryService()
    count = service.seed_from_csv(csv_path)
    print(f"Seeded {count} inventory records")


if __name__ == "__main__":
    asyncio.run(main())
