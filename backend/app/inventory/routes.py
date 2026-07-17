from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from app.inventory.service import InventoryService

router = APIRouter()


@router.post("/seed")
async def seed_inventory() -> dict[str, object]:
    service = InventoryService()
    workspace_root = Path(__file__).resolve().parents[3]
    candidate_paths = [
        workspace_root / "Data" / "inventory" / "sample_inventory_500_skus.csv",
        workspace_root / "data" / "inventory" / "sample_inventory_500_skus.csv",
        Path(__file__).resolve().parents[2] / "Data" / "inventory" / "sample_inventory_500_skus.csv",
        Path(__file__).resolve().parents[2] / "data" / "inventory" / "sample_inventory_500_skus.csv",
        Path(__file__).resolve().parents[1] / "Data" / "inventory" / "sample_inventory_500_skus.csv",
        Path(__file__).resolve().parents[1] / "data" / "inventory" / "sample_inventory_500_skus.csv",
    ]
    csv_path = next((path for path in candidate_paths if path.exists()), candidate_paths[0])
    count = service.seed_from_csv(csv_path)
    return {"count": count, "message": "Inventory seeded successfully"}


@router.get("", response_model=list[dict])
async def list_inventory(warehouse_code: str | None = Query(default=None)) -> list[dict]:
    service = InventoryService()
    return service.list_items(warehouse_code)


@router.get("/low-stock")
async def get_low_stock(warehouse_code: str | None = Query(default=None)) -> list[dict]:
    service = InventoryService()
    return service.get_low_stock(warehouse_code)


@router.get("/location/{location_code}")
async def get_location_items(location_code: str) -> list[dict]:
    service = InventoryService()
    return service.get_location_items(location_code)


@router.get("/replenishment-suggestions")
async def get_replenishment_suggestions(warehouse_code: str | None = Query(default=None)) -> list[dict]:
    service = InventoryService()
    return service.get_replenishment_suggestions(warehouse_code)


@router.get("/{sku}")
async def get_inventory_item(sku: str) -> dict:
    service = InventoryService()
    item = service.get_item(sku)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return item


