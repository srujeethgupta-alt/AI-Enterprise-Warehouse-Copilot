import { inject, Injectable } from '@angular/core';
import { catchError, forkJoin, map, of } from 'rxjs';
import { ApiService } from './api.service';
import { DocumentService } from './document.service';
import { InventoryService } from './inventory.service';
import { EvaluationService } from './evaluation.service';

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private api = inject(ApiService); private docs = inject(DocumentService); private inventory = inject(InventoryService); private evaluation = inject(EvaluationService);
  summary() {
    return forkJoin({
      health: this.api.get<{status: string}>('/health'), documents: this.docs.list(), inventory: this.inventory.list(),
      low: this.inventory.lowStock(), replenishment: this.inventory.replenishment(), evaluations: this.evaluation.results().pipe(catchError(() => of([]))),
    }).pipe(map(({health, documents, inventory, low, replenishment, evaluations}) => ({
      health: health.status, documents: documents.length, chunks: documents.reduce((sum, doc) => sum + doc.chunk_count, 0),
      inventory: inventory.length, low: low.length, overstock: inventory.filter(item => item.max_stock != null && item.available_qty > item.max_stock).length,
      critical: inventory.filter(item => item.risk_level === 'Critical').length,
      atRisk: inventory.filter(item => item.risk_level === 'At Risk').length,
      healthy: inventory.filter(item => item.risk_level === 'Healthy').length,
      replenishment: replenishment.length, top3: evaluations[0]?.top_3_accuracy ?? null,
      evaluationQueries: evaluations[0]?.total_queries ?? null,
    })));
  }
}
