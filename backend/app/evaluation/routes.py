from fastapi import APIRouter, Depends, HTTPException

from app.auth.routes import get_current_user
from app.evaluation.schemas import EvaluationRunRequest, EvaluationRunResponse
from app.evaluation.service import EvaluationService

router = APIRouter()


def require_evaluation_role(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") not in {"admin", "inventory_analyst"}:
        raise HTTPException(status_code=403, detail="Evaluation access is required")
    return user


@router.post("/run", response_model=EvaluationRunResponse)
async def run_evaluation(payload: EvaluationRunRequest, _user: dict = Depends(require_evaluation_role)) -> dict:
    try:
        return EvaluationService().run(
            top_k=payload.top_k,
            save_results=payload.save_results,
            with_generation=payload.with_generation,
        )
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/results")
async def get_evaluation_results(_user: dict = Depends(require_evaluation_role)) -> list[dict]:
    return EvaluationService().recent_results()


@router.get("/results/{evaluation_id}")
async def get_evaluation_result(evaluation_id: str, _user: dict = Depends(require_evaluation_role)) -> dict:
    result = EvaluationService().get_result(evaluation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Evaluation result not found")
    return result
