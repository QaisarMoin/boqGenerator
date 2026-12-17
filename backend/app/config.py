from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "August Tower AI Automated BOQ"
    app_version: str = "0.1.0-mvp"
    debug: bool = False

    # PostgreSQL
    database_url: str = "postgresql+psycopg2://boq_user:boq_password@localhost:5432/boq_db"

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    celery_task_always_eager: bool = False

    # S3-compatible storage (MinIO / AWS S3)
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin123"
    s3_bucket_name: str = "boq-drawings"
    s3_region: str = "us-east-1"
    local_storage_dir: str = "./storage_cache"

    # Auth
    jwt_secret_key: str = "change-this-in-production-august-tower-boq-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # Multimodal LLM API
    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # DWG licensed SDK / converter
    dwg_converter_bin: str = ""
    dwg_converter_type: str = "oda"

    # OCR
    tesseract_cmd: str = "tesseract"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
