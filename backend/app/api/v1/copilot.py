"""Session-protected grounded conversational copilot endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.config import get_settings
from app.repositories.firestore_repo import FirestoreRepository
from app.services.copilot_service import (
    ConversationTurnRecord,
    CopilotTurnResponse,
    GroundedCopilotService,
)
from app.services.session_service import GuestSessionService

router = APIRouter(prefix="/copilot", tags=["copilot"])


class CopilotMessageRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=1000)
    stage: Optional[str] = None
    locale: Optional[str] = None


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_copilot_service() -> GroundedCopilotService:
    return GroundedCopilotService(get_settings(), FirestoreRepository())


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
            detail="Active session_id is required for copilot.",
        )
    return sid


@router.post("/message", response_model=CopilotTurnResponse)
async def send_copilot_message(
    req: CopilotMessageRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    copilot: GroundedCopilotService = Depends(_get_copilot_service),
) -> CopilotTurnResponse:
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return await copilot.handle_message(
        session,
        message=req.message,
        stage=req.stage,
        locale=req.locale,
    )


@router.get("/history", response_model=List[ConversationTurnRecord])
def get_copilot_history(
    session_id: Optional[str] = Query(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    copilot: GroundedCopilotService = Depends(_get_copilot_service),
) -> List[ConversationTurnRecord]:
    sid = _require_sid(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return copilot.get_history(session)
