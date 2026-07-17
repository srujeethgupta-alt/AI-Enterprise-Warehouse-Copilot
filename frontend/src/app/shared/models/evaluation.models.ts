export interface EvaluationSummary {
  evaluation_id: string; total_queries: number; top_1_accuracy: number; top_3_accuracy: number;
  module_top_3_accuracy: number; average_retrieval_time_ms: number; failed_queries: number;
  created_at?: string; results_saved?: boolean;
}
