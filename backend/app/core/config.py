import json
from pathlib import Path
from pydantic import ConfigDict, Field, field_validator
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    app_name: str = "DataDoctor AI"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Security & Auth
    secret_key: str = Field(default="dev-only-datadoctor-change-in-production-9f8e7d6c5b4a")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ]
    cors_origin_regex: str | None = None
    rate_limit_per_minute: int = 180

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, v: object) -> object:
        if isinstance(v, str):
            s = v.strip()
            if not s:
                return []
            if s.startswith("["):
                return json.loads(s)
            return [origin.strip() for origin in s.split(",") if origin.strip()]
        return v

    # Database
    database_url: str = f"sqlite:///{(BASE_DIR / 'storage' / 'datadoctor.db').as_posix()}"

    # Private Storage (local or S3-compatible)
    storage_backend: str = "local"  # "local" or "s3"
    local_storage_path: str = (BASE_DIR / "storage" / "private").as_posix()
    temp_dir: str = (BASE_DIR / "storage" / "tmp").as_posix()
    s3_endpoint_url: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_bucket_name: str = "datadoctor-private"
    s3_region: str = "us-east-1"

    # Background Tasks (Celery + Redis, with local ThreadPool fallback)
    use_celery: bool = False
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # Dataset Limits & Resource Guards
    max_upload_mb: int = 25
    max_columns: int = 500
    allowed_extensions: tuple[str, ...] = (".csv", ".xlsx", ".json")
    csv_chunk_size: int = 50000
    processing_timeout_seconds: int = 180
    default_retention_days: int = 30

    # Optional LLM adapter (never required; deterministic fallback always active)
    llm_provider: str = "deterministic"  # "deterministic", "openai", "gemini"
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    llm_model: str | None = None

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
