"""Session-protected AI intent extraction & unified catalogue discovery endpoint."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.config import get_settings
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.services.discovery_service import (
    UnifiedDiscoveryResponse,
    UnifiedDiscoveryService,
)
from app.services.intent_service import IntentExtractionService
from app.services.session_service import GuestSessionService, SessionUpdateRequest

router = APIRouter(prefix="/discovery", tags=["discovery"])


class DiscoveryQueryRequest(BaseModel):
    """Citizen natural-language query for scheme/service discovery."""

    session_id: Optional[str] = None
    query: str = Field(..., min_length=1, max_length=1000)
    locale: Optional[str] = None
    limit: int = Field(default=8, ge=1, le=20)


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_intent_service() -> IntentExtractionService:
    return IntentExtractionService(get_settings())


def _get_discovery_service() -> UnifiedDiscoveryService:
    return UnifiedDiscoveryService(FirestoreRepository(), allow_synthetic_in_tests=False)


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


@router.post("/query", response_model=UnifiedDiscoveryResponse)
async def query_unified_discovery(
    req: DiscoveryQueryRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    intent_svc: IntentExtractionService = Depends(_get_intent_service),
    discovery_svc: UnifiedDiscoveryService = Depends(_get_discovery_service),
) -> UnifiedDiscoveryResponse:
    """Extract intent from citizen input and retrieve grounded published schemes/services."""
    resolved_session_id = req.session_id or x_session_id
    if not resolved_session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required for discovery.",
        )

    token = _extract_bearer(authorization)
    session, _ = session_svc.authenticate(resolved_session_id, token)
    effective_locale = req.locale or session.locale

    intent = await intent_svc.extract(req.query, locale=effective_locale)
    cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
    result = discovery_svc.discover(intent, cat_ctx, limit=req.limit)

    candidate_ids = [m.record_id for m in result.schemes]
    if candidate_ids:
        session_svc.update_session(
            resolved_session_id,
            token,
            SessionUpdateRequest(candidate_scheme_ids=candidate_ids),
        )

    return result
