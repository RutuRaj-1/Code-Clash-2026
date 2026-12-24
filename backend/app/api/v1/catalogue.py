"""Public citizen-facing discovery endpoints (never expose DRAFT/synthetic records)."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel

from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.services.catalogue_reader import PublicCatalogueService
from app.services.session_service import GuestSessionService
from app.services.shortlist_service import (
    SchemeDetailResponse,
    ServiceDetailResponse,
    ShortlistAndDetailService,
)

router = APIRouter(prefix="/catalogue", tags=["catalogue"])


class PublicDiscoveryResponse(BaseModel):
    items: List[Dict[str, Any]]
    total_returned: int
    published_only: bool = True


def _get_reader() -> PublicCatalogueService:
    return PublicCatalogueService(FirestoreRepository())


def _get_detail_service() -> ShortlistAndDetailService:
    return ShortlistAndDetailService(FirestoreRepository(), allow_synthetic_in_tests=False)


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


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


@router.get("/schemes/{scheme_id}", response_model=SchemeDetailResponse)
def get_public_scheme_detail(
    scheme_id: str,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    detail_svc: ShortlistAndDetailService = Depends(_get_detail_service),
    session_svc: GuestSessionService = Depends(_get_session_service),
) -> SchemeDetailResponse:
    """Return grounded, published-only scheme detail (with optional session eligibility)."""
    session = None
    if x_session_id and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            session, _ = session_svc.authenticate(x_session_id, token)
        except Exception:
            session = None
    return detail_svc.get_scheme_detail(scheme_id, session=session)


@router.get("/services/{service_id}", response_model=ServiceDetailResponse)
def get_public_service_detail(
    service_id: str,
    detail_svc: ShortlistAndDetailService = Depends(_get_detail_service),
) -> ServiceDetailResponse:
    """Return grounded, published-only government service detail."""
    return detail_svc.get_service_detail(service_id)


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


@router.get("/schemes/{scheme_id}", response_model=SchemeDetailResponse)
def get_public_scheme_detail(
    scheme_id: str,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    detail_svc: ShortlistAndDetailService = Depends(_get_detail_service),
    session_svc: GuestSessionService = Depends(_get_session_service),
) -> SchemeDetailResponse:
    """Return grounded, published-only scheme detail (with optional session eligibility)."""
    session = None
    if x_session_id and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            session, _ = session_svc.authenticate(x_session_id, token)
        except Exception:
            session = None
    return detail_svc.get_scheme_detail(scheme_id, session=session)


@router.get("/services/{service_id}", response_model=ServiceDetailResponse)
def get_public_service_detail(
    service_id: str,
    detail_svc: ShortlistAndDetailService = Depends(_get_detail_service),
) -> ServiceDetailResponse:
    """Return grounded, published-only government service detail."""
    return detail_svc.get_service_detail(service_id)
