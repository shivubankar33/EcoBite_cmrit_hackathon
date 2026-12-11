"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized backend settings managed via environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "EcoBite API"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"

    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    DATABASE_URL: str = "postgresql+pg8000://postgres:postgres@localhost:5432/ecobite"

    # Authentication & JWT
    JWT_SECRET_KEY: str = "dev-only-ecobite-secret-key-change-in-production-32b"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    PASSWORD_RESET_CODE_EXPIRE_MINUTES: int = 15
    ADMIN_BOOTSTRAP_NAME: str = "EcoBite Admin"
    ADMIN_BOOTSTRAP_EMAIL: str = ""
    ADMIN_BOOTSTRAP_PASSWORD: str = ""

    # Email / Gmail SMTP for verification codes
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True

    GOOGLE_MAPS_API_KEY: str = ""
    GOOGLE_MAPS_SERVER_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    CARBON_API_KEY: str = ""
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    QR_SIGNING_SECRET: str = ""
    YOLO_MODEL_PATH: str = "app/ai/weights/food_yolo.onnx"
    AI_CONFIDENCE_THRESHOLD: float = 0.25
    AI_NMS_IOU_THRESHOLD: float = 0.45

    # Media & Cloud Storage
    STORAGE_BACKEND: str = "local"  # "local" | "cloudinary" | "s3"
    PUBLIC_API_BASE_URL: str = "http://127.0.0.1:8000"
    MEDIA_UPLOAD_DIR: str = "uploads/food_images"
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_UPLOAD_PRESET: str = ""
    S3_BUCKET_NAME: str = ""
    S3_REGION: str = "us-east-1"
    S3_ENDPOINT_URL: str = ""
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""
    S3_PUBLIC_BASE_URL: str = ""

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.APP_ENV.strip().lower() == "production"

    @property
    def resolved_google_maps_server_key(self) -> str:
        """Return the private backend Google Maps server key without exposing it publicly."""
        return (self.GOOGLE_MAPS_SERVER_KEY or self.GOOGLE_MAPS_API_KEY).strip()

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize postgres:// or postgresql:// URLs to use the pg8000 driver."""
        if not isinstance(value, str):
            return value
        trimmed = value.strip()
        if trimmed.startswith("postgres://"):
            return "postgresql+pg8000://" + trimmed[len("postgres://") :]
        if trimmed.startswith("postgresql://"):
            return "postgresql+pg8000://" + trimmed[len("postgresql://") :]
        return trimmed

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated CORS origins from environment configuration."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
