"""Application configuration driven by environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for JANSETU AI 2.0 backend."""

    app_name: str = Field(default="JANSETU AI 2.0")
    app_version: str = Field(default="2.0.0")
    app_env: str = Field(default="development")
    api_v1_prefix: str = Field(default="/api/v1")

    frontend_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    firebase_project_id: str = Field(default="")
    firestore_emulator_host: str = Field(default="")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        """Parse comma-separated allowed CORS origins."""
        return [
            origin.strip()
            for origin in self.frontend_origins.split(",")
            if origin.strip()
        ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
