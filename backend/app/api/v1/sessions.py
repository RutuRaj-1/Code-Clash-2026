"""Guest session API endpoints."""

from typing import Dict, Optional

from fastapi import APIRouter, Depends, Header

from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import CitizenSession
from app.services.session_service import (
    GuestSessionService,
    SessionCreateRequest,
    SessionCreateResponse,
    SessionUpdateRequest,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


@router.post("", response_model=SessionCreateResponse, status_code=201)
def create_session(
    req: SessionCreateRequest,
    svc: GuestSessionService = Depends(_get_session_service),
) -> SessionCreateResponse:
    return svc.create_session(req)


@router.get("/{session_id}", response_model=CitizenSession)
def get_session(
    session_id: str,
    authorization: Optional[str] = Header(default=None),
    svc: GuestSessionService = Depends(_get_session_service),
) -> CitizenSession:
    session, _ = svc.authenticate(session_id, _extract_bearer(authorization))
    return session


@router.patch("/{session_id}", response_model=CitizenSession)
def update_session(
    session_id: str,
    patch: SessionUpdateRequest,
    authorization: Optional[str] = Header(default=None),
    svc: GuestSessionService = Depends(_get_session_service),
) -> CitizenSession:
    return svc.update_session(session_id, _extract_bearer(authorization), patch)


@router.delete("/{session_id}")
def delete_session(
    session_id: str,
    authorization: Optional[str] = Header(default=None),
    svc: GuestSessionService = Depends(_get_session_service),
) -> Dict[str, object]:
    deleted = svc.delete_session(session_id, _extract_bearer(authorization))
    return {"deleted": True, "session_id": session_id, "counts": deleted}
