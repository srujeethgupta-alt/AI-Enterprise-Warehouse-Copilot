from pydantic import BaseModel


class InventoryItem(BaseModel):
    sku: str
    item_name: str
    category: str
    warehouse_code: str
    warehouse_name: str
    location_code: str
    available_qty: int
    reserved_qty: int
    on_hand_qty: int
    reorder_point: int
    min_stock: int
    max_stock: int
    avg_daily_demand: int
    lead_time_days: int
    safety_stock: int
    recommended_order_qty: int
    stockout_risk: str
    supplier: str
    status: str
    last_updated: str
