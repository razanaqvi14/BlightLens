"""Application settings, read from environment variables (see .env.example)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    database_url: SecretStr | None = None
    data_retention_days: int = Field(default=180, ge=1, le=3650)

    # Comma-separated list of browser origins allowed to call the API.
    cors_origins: str = "http://localhost:3000"
    admin_api_key: SecretStr | None = None

    # Name of a header that the hosting platform always overwrites with the real
    # client address. Empty means: use the TCP peer and ignore all headers.
    client_ip_header: str = ""
    predict_rate_per_minute: int = Field(default=12, ge=1)
    predict_rate_global_per_minute: int = Field(default=90, ge=1)
    write_rate_per_minute: int = Field(default=10, ge=1)

    max_upload_mb: float = Field(default=8, gt=0, le=25)
    max_image_megapixels: float = Field(default=24, gt=0, le=50)
    inference_threads: int = Field(default=1, ge=1, le=8)
    max_waiting_predictions: int = Field(default=8, ge=1)

    @field_validator("database_url", "admin_api_key", mode="before")
    @classmethod
    def blank_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def check_production(self) -> "Settings":
        if self.environment == "production":
            if "*" in self.allowed_origins:
                raise ValueError("CORS_ORIGINS must list explicit origins in production")
            if self.admin_api_key and len(self.admin_api_key.get_secret_value()) < 24:
                raise ValueError("ADMIN_API_KEY must have at least 24 characters")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [item.strip().rstrip("/") for item in self.cors_origins.split(",") if item.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)

    @property
    def sqlalchemy_url(self) -> str | None:
        """Accept the URL exactly as Neon shows it and select the psycopg 3 driver."""
        if self.database_url is None:
            return None
        url = self.database_url.get_secret_value().strip()
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        if not url.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
