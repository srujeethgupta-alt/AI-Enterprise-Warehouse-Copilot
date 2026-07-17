from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://localhost:27017"
    database_name: str = "warehouse_ai_copilot"

    jwt_secret: str = "replace-with-long-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    llm_provider: str = "gemini"
    google_api_key: str = ""
    openai_api_key: str = ""
    allow_openai: bool = False

    gemini_chat_model: str = "gemini-3.1-flash-lite"
    gemini_embedding_model: str = "models/gemini-embedding-2"
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    default_top_k: int = 3
    max_top_k: int = 8
    enable_embedding_cache: bool = True

    chroma_persist_dir: str = "./storage/chroma"
    upload_dir: str = "./storage/uploads"
    frontend_origin: str = "http://localhost:4200"

    class Config:
        env_file = str(Path(__file__).resolve().parents[1] / ".env")
        extra = "ignore"


settings = Settings()


def validate_llm_settings() -> None:
    provider = settings.llm_provider.lower()
    if provider == "openai":
        if not settings.allow_openai:
            raise RuntimeError(
                "OpenAI usage is disabled. Set ALLOW_OPENAI=true to use OpenAI."
            )
        if not settings.openai_api_key:
            raise RuntimeError(
                "OpenAI API key is not configured. Set OPENAI_API_KEY or switch LLM_PROVIDER=gemini."
            )
    elif provider == "gemini":
        if not settings.google_api_key:
            raise RuntimeError("Google Gemini API key is not configured. Set GOOGLE_API_KEY.")
    else:
        raise RuntimeError("Unsupported LLM_PROVIDER. Use LLM_PROVIDER=gemini.")


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_backend_root() -> Path:
    return Path(__file__).resolve().parents[1]
