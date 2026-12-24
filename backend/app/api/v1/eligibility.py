"""Session-protected deterministic eligibility & adaptive questionnaire APIs."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.repositories.firestore_repo import FirestoreRepository
from app.services.eligibility_service import (
    EligibilityService,
    EligibilitySummaryResponse,
    EvaluateRequest,
    FactConfirmRequest,
    FactSkipRequest,
)
from app.services.session_service import GuestSessionService

router = APIRouter(prefix="/eligibility", tags=["eligibility"])


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_eligibility_service() -> EligibilityService:
    return EligibilityService(FirestoreRepository(), allow_synthetic_in_tests=False)


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _require_session_id(body_id: Optional[str], header_id: Optional[str]) -> str:
    resolved = body_id or header_id
    if not resolved:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required for eligibility screening.",
        )
    return resolved


@router.get("/questionnaire", response_model=EligibilitySummaryResponse)
def get_questionnaire(
    session_id: Optional[str] = Query(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    elig_svc: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilitySummaryResponse:
    """Return adaptive unresolved questions, confirmed facts, and current screening summary."""
    sid = _require_session_id(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return elig_svc.evaluate(session)


@router.post("/facts", response_model=EligibilitySummaryResponse)
def confirm_fact(
    req: FactConfirmRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    elig_svc: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilitySummaryResponse:
    """Confirm or edit a citizen fact, invalidate obsolete evaluations, and recompute."""
    sid = _require_session_id(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return elig_svc.confirm_fact(session, req)


@router.post("/skip", response_model=EligibilitySummaryResponse)
def skip_fact(
    req: FactSkipRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    elig_svc: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilitySummaryResponse:
    """Mark a fact_key as 'I don't know', invalidate obsolete evaluations, and recompute."""
    sid = _require_session_id(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return elig_svc.skip_fact(session, req.fact_key)


@router.post("/evaluate", response_model=EligibilitySummaryResponse)
def evaluate_eligibility(
    req: EvaluateRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    elig_svc: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilitySummaryResponse:
    """Run deterministic tri-state eligibility evaluation for candidate or requested schemes."""
    sid = _require_session_id(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return elig_svc.evaluate(session, scheme_ids=req.scheme_ids)
