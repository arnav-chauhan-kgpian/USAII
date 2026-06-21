"""
Runtime settings for the Sentinel API.

Safe defaults so the API runs out of the box on SQLite with no external infra,
but every value is overridable via environment variables (or apps/api/.env) for
production on Render (Postgres + Redis + Groq/OpenAI).
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    app_name: str = "Sentinel"
    api_version: str = "v1"
    environment: str = "development"  # development | production
    debug: bool = True

    # Database — SQLite by default; Postgres on Render via DATABASE_URL.
    database_url: str = "sqlite+aiosqlite:///./sentinel.db"

    # Redis — cache, rate-limit store, queue broker
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    jwt_secret_key: str = "dev-insecure-change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24
    cookie_secure: bool = False  # True in production (HTTPS only)
    cookie_name: str = "sentinel_token"

    # LLM narration (explanations only — never the eligibility decision)
    enable_llm: bool = True
    llm_provider: str = "groq"  # "groq" | "openai"
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "llama-3.3-70b-versatile"
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4.1"

    # CORS (comma-separated env → list)
    cors_allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Rate limiting
    rate_limit_default: str = "120/minute"
    rate_limit_eligibility: str = "30/minute"
    rate_limit_auth: str = "10/minute"

    # Observability
    sentry_dsn: str = ""

    # AI thresholds
    eligibility_auto_approve_threshold: float = 0.85
    eligibility_soft_review_threshold: float = 0.60

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def llm_active(self) -> bool:
        if not self.enable_llm:
            return False
        return bool(self.groq_api_key) if self.llm_provider == "groq" else bool(self.openai_api_key)

    @property
    def active_chat_model(self) -> str:
        return self.groq_model if self.llm_provider == "groq" else self.openai_chat_model


settings = Settings()
