from pathlib import Path
from app.inventory.service import InventoryService

service = InventoryService()
csv_path = Path(r"c:\Users\shara\Desktop\warehouse-ai-copilot\Data\inventory\sample_inventory_500_skus.csv")
service.seed_from_csv(csv_path)
print('low-stock-count', len(service.get_low_stock('WH-01')))
print('warehouse-items', len(service.list_items('WH-01')))
print('sample', service.get_item('SKU-1001'))
