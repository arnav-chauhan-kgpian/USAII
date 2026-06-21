"""Application configuration via pydantic-settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")

    # App
    app_name: str = "Sentinel"
    api_version: str = "v1"
    debug: bool = False

    # Database
    database_url: str
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 3600

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # OpenAI
    openai_api_key: str
    openai_chat_model: str = "gpt-4.1"
    openai_embedding_model: str = "text-embedding-3-large"
    openai_embedding_dimensions: int = 1536
    openai_max_tokens: int = 4096
    openai_temperature: float = 0.1

    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_storage_bucket: str = "benefit-documents"

    # Upload limits
    max_upload_size_mb: int = 10

    # CORS
    cors_allowed_origins: list[str] = ["http://localhost:3000"]

    # AI thresholds
    eligibility_auto_approve_threshold: float = 0.85
    eligibility_soft_review_threshold: float = 0.60
    rag_top_k_retrieve: int = 20
    rag_top_k_rerank: int = 5

    # SLA (hours)
    default_review_sla_hours: int = 24
    urgent_review_sla_hours: int = 4
    high_review_sla_hours: int = 8

    # LangChain
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "sentinel"


settings = Settings()  # type: ignore[call-arg]
