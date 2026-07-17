from fastapi import APIRouter

router = APIRouter()


@router.get("/summary")
async def dashboard_summary() -> dict[str, object]:
    return {
        "total_documents": 0,
        "total_chunks": 0,
        "total_inventory_records": 0,
        "low_stock_item_count": 0,
        "overstock_item_count": 0,
        "total_chat_queries": 0,
        "recent_chat_questions": [],
        "evaluation_top3_accuracy": None,
    }
