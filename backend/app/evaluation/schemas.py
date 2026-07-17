from pydantic import BaseModel, Field


class EvaluationRunRequest(BaseModel):
    top_k: int = Field(default=3, ge=1, le=8)
    save_results: bool = True
    with_generation: bool = False


class EvaluationRunResponse(BaseModel):
    evaluation_id: str
    total_queries: int
    top_1_accuracy: float
    top_3_accuracy: float
    module_top_3_accuracy: float
    average_retrieval_time_ms: float
    failed_queries: int
    results_saved: bool
