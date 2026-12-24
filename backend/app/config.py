"""Application configuration driven by environment variables."""

import json
from functools import lru_cache
from pathlib import Path
from typing import FrozenSet, List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_LEGACY_PROJECT_IDS = frozenset({"jansetu-ai-6bbcb"})


class ConfigurationError(RuntimeError):
    """Raised when Firebase or runtime configuration fails safety validation."""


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
    google_application_credentials: str = Field(default="")
    firestore_emulator_host: str = Field(default="")

    catalogue_cache_ttl_seconds: int = Field(default=60, ge=0)
    catalogue_cache_max_entries: int = Field(default=512, ge=1)

    # Publication governance. No reviewer is authorized until explicitly configured.
    authorized_reviewer_ids: str = Field(default="")
    source_max_age_days: int = Field(default=90, ge=1)

    # Sarvam AI Speech (server-side only; never exposed to frontend)
    sarvam_api_key: str = Field(default="")
    sarvam_base_url: str = Field(default="https://api.sarvam.ai")
    sarvam_stt_model: str = Field(default="saaras:v4")
    sarvam_tts_model: str = Field(default="bulbul:v3")
    sarvam_timeout_seconds: float = Field(default=15.0, ge=1.0)
    speech_max_audio_bytes: int = Field(default=2_097_152, ge=1024)
    speech_max_duration_seconds: int = Field(default=30, ge=1, le=30)
    speech_max_tts_chars: int = Field(default=1000, ge=10, le=2500)

    # LLM Intent Extraction (server-side only)
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    sarvam_llm_model: str = Field(default="sarvam-105b-conversations")
    llm_timeout_seconds: float = Field(default=10.0, ge=1.0)
    document_max_upload_bytes: int = Field(default=5_242_880, ge=1024)
    document_timeout_seconds: float = Field(default=20.0, ge=1.0)

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), ".env"),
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

    @property
    def authorized_reviewers(self) -> FrozenSet[str]:
        """Parse the comma-separated reviewer allowlist (empty means nobody)."""
        return frozenset(
            item.strip()
            for item in self.authorized_reviewer_ids.split(",")
            if item.strip()
        )

    @property
    def is_emulator(self) -> bool:
        """Return True when configured to use the isolated Firestore Emulator."""
        return bool(self.firestore_emulator_host.strip())

    def resolved_credentials_path(self) -> Optional[Path]:
        """Resolve GOOGLE_APPLICATION_CREDENTIALS relative to repo root if needed."""
        raw = self.google_application_credentials.strip()
        if not raw:
            return None
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = REPO_ROOT / candidate
        return candidate.resolve()

    def effective_project_id(self) -> str:
        """Return the active Firebase project ID for emulator or live mode."""
        configured = self.firebase_project_id.strip()
        if configured:
            return configured
        if self.is_emulator:
            return "demo-codeclash-2026"
        return ""

    def validate_firebase_config(self) -> None:
        """Fail-closed validation preventing emulator-in-prod or legacy project leaks."""
        project_id = self.firebase_project_id.strip()
        if project_id in FORBIDDEN_LEGACY_PROJECT_IDS:
            raise ConfigurationError(
                f"Legacy project '{project_id}' is forbidden in JANSETU AI 2.0."
            )

        if self.app_env == "production" and self.is_emulator:
            raise ConfigurationError(
                "FIRESTORE_EMULATOR_HOST must not be set when APP_ENV=production."
            )

        if self.is_emulator:
            return

        creds_path = self.resolved_credentials_path()
        if creds_path is None:
            return

        if not creds_path.is_file():
            raise ConfigurationError(
                "Configured GOOGLE_APPLICATION_CREDENTIALS file does not exist."
            )

        try:
            data = json.loads(creds_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigurationError(
                "Configured GOOGLE_APPLICATION_CREDENTIALS is not valid JSON."
            ) from exc

        cred_project = str(data.get("project_id", "")).strip()
        if cred_project in FORBIDDEN_LEGACY_PROJECT_IDS:
            raise ConfigurationError(
                f"Legacy project credentials '{cred_project}' are forbidden."
            )
        if project_id and cred_project and cred_project != project_id:
            raise ConfigurationError(
                "GOOGLE_APPLICATION_CREDENTIALS project_id does not match FIREBASE_PROJECT_ID."
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
