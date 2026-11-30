from functools import lru_cache
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from backend/.env and environment variables."""

    app_name: str = "WebTrace AI"
    app_version: str = "0.1.0"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str = "gemini-3.5-flash-lite,gemini-3.1-flash-lite"
    gemini_rpm_limit: int = 12
    gemini_rate_limit_retries: int = 2
    gemini_rate_limit_backoff_seconds: float = 15.0

    max_pages_per_task: int = 5
    max_nav_steps: int = 8
    page_timeout_ms: int = 20000
    low_memory_mode: bool = False
    search_provider: str = "duckduckgo"
    search_results_limit: int = 6

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    database_path: str = "data/webtrace.db"
    database_url: str = ""
    auth_secret_key: str = ""
    auth_token_expire_hours: int = 72

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_gemini_configured(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def effective_low_memory_mode(self) -> bool:
        return bool(self.low_memory_mode or os.getenv("RENDER", "").strip().lower() == "true")

    @property
    def resolved_database_path(self) -> Path:
        db_path = Path(self.database_path)
        if not db_path.is_absolute():
            return BASE_DIR / db_path
        return db_path


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
