from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.routes import router as auth_router
from app.chat.routes import router as chat_router
from app.dashboard.routes import router as dashboard_router
from app.database import connect_to_database
from app.documents.routes import router as documents_router
from app.evaluation.routes import router as evaluation_router
from app.inventory.routes import router as inventory_router
from app.rag.routes import router as rag_router
from app.config import settings

app = FastAPI(title="Enterprise Warehouse AI Copilot", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:4200", "http://127.0.0.1:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event() -> None:
    await connect_to_database()


@app.get("/health")
async def health() -> dict[str, object]:
    return {"status": "ok", "service": "warehouse-ai-copilot"}


app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(documents_router, prefix="/documents", tags=["documents"])
app.include_router(inventory_router, prefix="/inventory", tags=["inventory"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(evaluation_router, prefix="/evaluation", tags=["evaluation"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
app.include_router(rag_router, prefix="/rag", tags=["rag"])
