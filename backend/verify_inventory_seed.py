from pathlib import Path
from app.inventory.service import InventoryService

service = InventoryService()
path = Path(r"c:\Users\shara\Desktop\warehouse-ai-copilot\Data\inventory\sample_inventory_500_skus.csv")
print(service.seed_from_csv(path))
