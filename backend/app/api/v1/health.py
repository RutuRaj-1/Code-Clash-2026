"""Health check endpoint for JANSETU AI 2.0."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.domain.taxonomy import (
    SECTORS,
    SUPPORTED_LOCALES,
    TARGET_DISTINCT_SERVICES,
    TARGET_SECTOR_COUNT,
    TARGET_TOTAL_SCHEMES,
)
from app.schemas.health import ArchitectureCapacity, HealthResponse, SectorSummary

router = APIRouter(tags=["health"])


def _resolve_database_mode(settings: Settings) -> str:
    """Return honest Firestore configuration mode without probing external services."""
    if settings.firestore_emulator_host.strip():
        return "emulator"
    if settings.firebase_project_id.strip():
        return "configured"
    return "unconfigured"


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service liveness, database config state, and modular capacity metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        database_mode=_resolve_database_mode(settings),
        architecture=ArchitectureCapacity(
            target_schemes=TARGET_TOTAL_SCHEMES,
            target_sectors=TARGET_SECTOR_COUNT,
            target_services=TARGET_DISTINCT_SERVICES,
            sectors=[
                SectorSummary(
                    id=sector.id,
                    name=sector.name,
                    target_scheme_count=sector.target_scheme_count,
                )
                for sector in SECTORS
            ],
            supported_locales=list(SUPPORTED_LOCALES),
        ),
    )
