import json
from urllib.parse import urlsplit
from pathlib import Path
from typing import Literal
from pydantic import model_validator, SecretStr, ConfigDict, Field, field_validator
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
    storage_backend: Literal["local", "s3"] = "local"  # "local" or "s3"
    local_storage_path: str = (BASE_DIR / "storage" / "private").as_posix()
    temp_dir: str = (BASE_DIR / "storage" / "tmp").as_posix()
    s3_endpoint_url: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    s3_bucket_name: str = "datadoctor-private"
    s3_region: str = "us-east-1"

    platform_operators: list[str] = Field(default_factory=list)
    notification_hooks: dict[str, SecretStr] = Field(default_factory=dict)
    smtp_host: str = ""
    smtp_port: int = Field(default=465, ge=1, le=65535)
    smtp_sender: str = ""
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")

    trial_days: int = Field(default=14, ge=1, le=365)
    report_retention_days: int = Field(default=0, ge=0, le=3650)
    plan_overrides: dict[str, dict] = Field(default_factory=dict)
    grace_days: int = Field(default=3, ge=0, le=30)
    file_sources: dict[str, dict] = Field(default_factory=dict)
    mongo_sources: dict[str, dict] = Field(default_factory=dict)
    mysql_sources: dict[str, dict] = Field(default_factory=dict)
    postgres_sources: dict[str, dict] = Field(default_factory=dict)
    connector_key: SecretStr | None = None

    # Background Tasks (Celery + Redis, with local ThreadPool fallback)
    use_celery: bool = False
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # Dataset Limits & Resource Guards
    max_upload_mb: int = 25
    max_dataset_cells: int = Field(default=5_000_000, ge=1)
    health_weights: tuple[float, float, float, float, float] = (35, 20, 20, 15, 10)

    @field_validator("health_weights")
    @classmethod
    def positive_weights(cls, values):
        if not all(0 < v <= 1000 for v in values):
            raise ValueError("All five health weights must be positive and at most 1000.")
        return values

    max_columns: int = 500
    allowed_extensions: tuple[str, ...] = (".csv", ".xlsx", ".json")
    csv_chunk_size: int = 50000
    processing_timeout_seconds: int = 180
    snapshot_history_days: int = Field(180, ge=1, le=3650)
    default_retention_days: int = 30

    @model_validator(mode="after")
    def deployments(self):
        if self.environment not in {"development", "test", "production"}:
            raise ValueError("Set a recognized deployment environment.")
        for name, values in self.plan_overrides.items():
            if name not in {"trial", "starter", "professional", "business", "enterprise"}:
                raise ValueError("Unknown subscription plan.")
            for key, value in values.items():
                if key in {"teams", "rules", "advanced_reports"}:
                    if type(value) is not bool:
                        raise ValueError("Feature flags must be booleans.")
                elif (key not in {"price", "annual_price", "storage_mb", "monitors", "sources",
                                  "training_jobs", "datasets", "members", "workspaces", "history_days",
                                  "min_interval"} or type(value) is not int or value < 0
                      or (key == "min_interval" and value < 15) or (key == "history_days" and value < 1)):
                    raise ValueError("Invalid subscription limit.")
        if self.environment == "production":
            from cryptography.fernet import Fernet
            try:
                Fernet(self.connector_key.get_secret_value() if self.connector_key else "")
            except (ValueError, TypeError):
                raise ValueError("Configure CONNECTOR_KEY with a dedicated Fernet key.") from None
            if not self.use_celery or self.storage_backend != "s3" or not self.s3_access_key or not self.s3_secret_key:
                raise ValueError("Production requires a dedicated broker and private object credentials.")
            if self.s3_secret_key.startswith(("replace-", "change-me")) or len(self.s3_secret_key) < 24:
                raise ValueError("Configure a separate private storage secret.")
            database = urlsplit(self.database_url)
            if not database.password or database.password.startswith(("replace-", "change-me")):
                raise ValueError("A database credential is required.")
            if len({self.secret_key, self.connector_key.get_secret_value(), self.s3_secret_key, database.password}) < 4:
                raise ValueError("Do not reuse service credentials.")
            if any(not urlsplit(o).hostname or urlsplit(o).netloc != o[8:] or "@" in o for o in self.cors_origins):
                raise ValueError("CORS origins must contain only a scheme, host and optional port.")
            if len(self.secret_key) < 32 or self.secret_key.startswith(("dev-only", "replace-", "change-me")):
                raise ValueError("Configure a new high-entropy SECRET_KEY.")
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError("Production requires PostgreSQL with psycopg.")
            if self.cors_origin_regex or not self.cors_origins or any(
                not origin.startswith("https://") or "*" in origin for origin in self.cors_origins
            ):
                raise ValueError("Use explicit HTTPS CORS_ORIGINS for production.")
        return self

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True)


settings = Settings()
