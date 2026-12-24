"""Health check endpoint for JANSETU AI 2.0."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from app.domain.taxonomy import (
    SECTORS,
    SUPPORTED_LOCALES,
    TARGET_DISTINCT_SERVICES,
    TARGET_SECTOR_COUNT,
    TARGET_TOTAL_SCHEMES,
)
from app.repositories.firebase_client import probe_firestore_health
from app.schemas.health import ArchitectureCapacity, HealthResponse, SectorSummary

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def get_health(
    probe: bool = Query(
        default=False,
        description="When true, execute a lightweight cached Firestore connectivity probe.",
    ),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Return service liveness, database config/probe state, and modular capacity metadata."""
    db_status = probe_firestore_health(settings, probe=probe)
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        database_mode=db_status.mode,
        database_detail=db_status.detail,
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
