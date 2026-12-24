"""Pydantic schemas for service health and architecture capacity."""

from typing import List

from pydantic import BaseModel, Field


class SectorSummary(BaseModel):
    """Summary of a supported government scheme sector."""

    id: str = Field(..., description="Canonical sector identifier")
    name: str = Field(..., description="Human-readable sector name")
    target_scheme_count: int = Field(
        ..., ge=1, description="Target verified schemes in this sector"
    )


class ArchitectureCapacity(BaseModel):
    """Configured platform capacity across schemes, sectors, and services."""

    target_schemes: int = Field(..., ge=1)
    target_sectors: int = Field(..., ge=1)
    target_services: int = Field(..., ge=1)
    sectors: List[SectorSummary]
    supported_locales: List[str]


class HealthResponse(BaseModel):
    """Health check response returned by GET /api/v1/health."""

    status: str = Field(..., description="Service health status ('ok')")
    service: str = Field(..., description="Application name")
    version: str = Field(..., description="Semantic version")
    environment: str = Field(..., description="Runtime environment")
    timestamp_utc: str = Field(..., description="Current UTC timestamp in ISO-8601")
    database_mode: str = Field(
        ...,
        description="Firestore connection state ('emulator', 'configured', 'connected', 'unavailable', or 'unconfigured')",
    )
    database_detail: str | None = Field(
        default=None,
        description="Optional non-sensitive diagnostic detail for database state",
    )
    architecture: ArchitectureCapacity
