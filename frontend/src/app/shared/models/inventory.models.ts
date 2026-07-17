export interface InventoryItem {
  sku: string; item_name: string; warehouse_code: string; warehouse_name: string;
  location_code: string; available_qty: number; reserved_qty: number; on_hand_qty: number;
  reorder_point: number; stockout_risk: string; recommended_order_qty: number;
  supplier: string; status: string; max_stock?: number;
}
