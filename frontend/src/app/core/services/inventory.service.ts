import { inject, Injectable } from '@angular/core';
import { ApiService } from './api.service';
import { InventoryItem } from '../../shared/models/inventory.models';

@Injectable({ providedIn: 'root' })
export class InventoryService {
  private api = inject(ApiService);
  list(warehouse?: string) { return this.api.get<InventoryItem[]>(`/inventory${warehouse ? `?warehouse_code=${warehouse}` : ''}`); }
  lowStock(warehouse?: string) { return this.api.get<InventoryItem[]>(`/inventory/low-stock${warehouse ? `?warehouse_code=${warehouse}` : ''}`); }
  replenishment(warehouse?: string) { return this.api.get<InventoryItem[]>(`/inventory/replenishment-suggestions${warehouse ? `?warehouse_code=${warehouse}` : ''}`); }
}
