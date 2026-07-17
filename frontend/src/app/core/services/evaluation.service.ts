import { inject, Injectable } from '@angular/core';
import { ApiService } from './api.service';
import { EvaluationSummary } from '../../shared/models/evaluation.models';

@Injectable({ providedIn: 'root' })
export class EvaluationService {
  private api = inject(ApiService);
  results() { return this.api.get<EvaluationSummary[]>('/evaluation/results'); }
  run() { return this.api.post<EvaluationSummary>('/evaluation/run', { top_k: 3, save_results: true, with_generation: false }); }
}
