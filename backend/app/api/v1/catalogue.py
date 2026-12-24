"""Public citizen-facing discovery endpoints (never expose DRAFT/synthetic records)."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.services.catalogue_reader import PublicCatalogueService

router = APIRouter(prefix="/catalogue", tags=["catalogue"])


class PublicDiscoveryResponse(BaseModel):
    items: List[Dict[str, Any]]
    total_returned: int
    published_only: bool = True


def _get_reader() -> PublicCatalogueService:
    return PublicCatalogueService(FirestoreRepository())


def _matches_query(item: Dict[str, Any], q: Optional[str]) -> bool:
    if not q or not q.strip():
        return True
    needle = q.strip().lower()
    blob = " ".join(
        [
            str(item.get("canonical_slug", "")),
            str(item.get("sector", "")),
            str(item.get("service_category", "")),
            str(item.get("department", "")),
            str(item.get("title", "")),
            str(item.get("name", "")),
            str(item.get("short_description", "")),
            str(item.get("purpose", "")),
        ]
    ).lower()
    return needle in blob


@router.get("/schemes", response_model=PublicDiscoveryResponse)
def list_public_schemes(
    sector: Optional[str] = Query(default=None),
    state_code: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=100),
    reader: PublicCatalogueService = Depends(_get_reader),
) -> PublicDiscoveryResponse:
    ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
    items = reader.list_published_schemes(
        ctx, sector=sector, state_code=state_code, limit=limit
    )
    filtered = [item for item in items if _matches_query(item, q)]
    return PublicDiscoveryResponse(items=filtered, total_returned=len(filtered))


@router.get("/services", response_model=PublicDiscoveryResponse)
def list_public_services(
    service_category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=100),
    reader: PublicCatalogueService = Depends(_get_reader),
) -> PublicDiscoveryResponse:
    ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
    items = reader.list_published_services(
        ctx, service_category=service_category, limit=limit
    )
    filtered = [item for item in items if _matches_query(item, q)]
    return PublicDiscoveryResponse(items=filtered, total_returned=len(filtered))
