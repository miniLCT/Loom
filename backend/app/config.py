from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Loom"
    app_env: str = "development"
    log_level: str = "INFO"

    # Default zero-dependency SQLite; override with PostgreSQL URL in production
    database_url: str = "sqlite+aiosqlite:///./data/loom.db"
    redis_url: str = ""

    # OpenAI-compatible LLM configuration (works with Gemini, OpenAI, DeepSeek, Ollama)
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    # Scheduler & ingestion
    scheduler_enabled: bool = True
    fetch_timeout_seconds: int = 15
    fetch_concurrency: int = 6

    # Default push credentials
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    feishu_webhook_url: str = ""

    # Config paths
    seed_config_path: str = "../config/seed_sources.yaml"

    # CORS
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @property
    def resolved_seed_path(self) -> Path:
        candidate = Path(self.seed_config_path)
        if candidate.is_absolute():
            return candidate
        # Resolve relative to backend root
        backend_root = Path(__file__).resolve().parent.parent
        return (backend_root / candidate).resolve()

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key.strip())


settings = Settings()
