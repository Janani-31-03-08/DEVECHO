from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = "Project ECHO Backend"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "text-embedding-004"

    # Storage
    database_url: str = "sqlite:///./echo_memory.db"
    chroma_persist_dir: str = "./chroma_db"
    upload_dir: str = "./uploads"

    # Document processing
    max_upload_size_mb: int = 25
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Freshness thresholds (days)
    freshness_aging_days: int = 90
    freshness_outdated_days: int = 180

    # Optional AI feature flags
    enable_decision_extraction: bool = False
    enable_compatibility_extraction: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        Path(self.chroma_persist_dir).mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
