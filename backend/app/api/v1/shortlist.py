"""Session-protected shortlisting, selection, and comparison endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.repositories.firestore_repo import FirestoreRepository
from app.services.session_service import GuestSessionService
from app.services.shortlist_service import (
    SchemeDetailResponse,
    ShortlistAndDetailService,
    ShortlistResponse,
)

router = APIRouter(prefix="/shortlist", tags=["shortlist"])


class SelectSchemeRequest(BaseModel):
    session_id: Optional[str] = None
    scheme_id: str = Field(..., min_length=3, max_length=120)


class CompareSchemesRequest(BaseModel):
    session_id: Optional[str] = None
    scheme_ids: List[str] = Field(..., min_length=1, max_length=3)


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_shortlist_service() -> ShortlistAndDetailService:
    return ShortlistAndDetailService(FirestoreRepository(), allow_synthetic_in_tests=False)


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _require_sid(body_id: Optional[str], header_id: Optional[str]) -> str:
    sid = body_id or header_id
    if not sid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required.",
        )
    return sid


@router.get("", response_model=ShortlistResponse)
def get_shortlist(
    session_id: Optional[str] = Query(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    svc: ShortlistAndDetailService = Depends(_get_shortlist_service),
) -> ShortlistResponse:
    """Return grouped & ranked shortlist for the active citizen session."""
    sid = _require_sid(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return svc.build_shortlist(session)


@router.post("/select", response_model=SchemeDetailResponse)
def select_scheme(
    req: SelectSchemeRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    svc: ShortlistAndDetailService = Depends(_get_shortlist_service),
) -> SchemeDetailResponse:
    """Persist selected scheme and active version ID on the citizen session."""
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return svc.select_scheme(session, req.scheme_id)


@router.post("/compare", response_model=List[SchemeDetailResponse])
def compare_schemes(
    req: CompareSchemesRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    svc: ShortlistAndDetailService = Depends(_get_shortlist_service),
) -> List[SchemeDetailResponse]:
    """Compare up to 3 published schemes side-by-side."""
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return svc.compare_schemes(req.scheme_ids, session)
