"""Guest citizen session management with token hashing and cascading deletion."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.repositories.boundary import CITIZEN_COLLECTIONS, AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import CitizenSession, WorkflowStage

SESSION_TTL_HOURS = 24


class SessionCreateRequest(BaseModel):
    locale: str = Field(default="en-IN")
    consent_accepted: bool = Field(default=False)


class SessionUpdateRequest(BaseModel):
    locale: Optional[str] = None
    stage: Optional[WorkflowStage] = None
    need_query: Optional[str] = Field(default=None, max_length=1000)
    selected_scheme_id: Optional[str] = None
    candidate_scheme_ids: Optional[list[str]] = None


class SessionCreateResponse(BaseModel):
    session: CitizenSession
    guest_token: str


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class GuestSessionService:
    """Manages consent-gated, Bearer-authenticated citizen guest sessions."""

    def __init__(self, repo: FirestoreRepository) -> None:
        self._repo = repo

    def create_session(self, req: SessionCreateRequest) -> SessionCreateResponse:
        if not req.consent_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Explicit consent_accepted=true is required before creating a session.",
            )

        now = datetime.now(timezone.utc)
        expires = now + timedelta(hours=SESSION_TTL_HOURS)
        session_id = f"sess_{secrets.token_hex(12)}"
        guest_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(guest_token)

        session = CitizenSession(
            session_id=session_id,
            locale=req.locale,  # validated by Pydantic Literal
            consent_accepted=True,
            stage=WorkflowStage.NEED_INTAKE,
            created_at=now,
            updated_at=now,
            expires_at=expires,
        )

        record = session.model_dump(mode="json")
        record["guest_token_hash"] = token_hash

        sys_ctx = AccessContext(actor_role="system")
        self._repo.set_doc("sessions", session_id, record, sys_ctx)
        return SessionCreateResponse(session=session, guest_token=guest_token)

    def authenticate(self, session_id: str, bearer_token: Optional[str]) -> Tuple[CitizenSession, AccessContext]:
        if not bearer_token or not bearer_token.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Bearer session token.",
            )

        sys_ctx = AccessContext(actor_role="system")
        raw = self._repo.get_doc("sessions", session_id, sys_ctx)
        if raw is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found.",
            )

        stored_hash = str(raw.get("guest_token_hash", ""))
        provided_hash = _hash_token(bearer_token.strip())
        if not stored_hash or not hmac.compare_digest(stored_hash, provided_hash):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid session token for this session.",
            )

        session = CitizenSession(**{k: v for k, v in raw.items() if k != "guest_token_hash"})
        if session.expires_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has expired.",
            )

        return session, AccessContext(actor_role="citizen", session_id=session_id)

    def update_session(
        self, session_id: str, bearer_token: Optional[str], patch: SessionUpdateRequest
    ) -> CitizenSession:
        session, _ = self.authenticate(session_id, bearer_token)
        updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc).isoformat()}
        if patch.locale is not None:
            updates["locale"] = patch.locale
        if patch.stage is not None:
            updates["stage"] = patch.stage.value
        if patch.selected_scheme_id is not None:
            updates["selected_scheme_id"] = patch.selected_scheme_id
        if patch.candidate_scheme_ids is not None:
            updates["candidate_scheme_ids"] = patch.candidate_scheme_ids

        sys_ctx = AccessContext(actor_role="system")
        self._repo.set_doc("sessions", session_id, updates, sys_ctx, merge=True)
        merged = session.model_dump()
        merged.update(updates)
        return CitizenSession(**merged)

    def delete_session(self, session_id: str, bearer_token: Optional[str]) -> Dict[str, int]:
        _, citizen_ctx = self.authenticate(session_id, bearer_token)
        sys_ctx = AccessContext(actor_role="system")
        deleted_counts: Dict[str, int] = {}

        for col in sorted(CITIZEN_COLLECTIONS):
            if col == "sessions":
                continue
            rows = self._repo.query_docs(col, citizen_ctx, limit=500)
            for row in rows:
                doc_id = str(row.get("id", ""))
                if doc_id:
                    self._repo.delete_doc(col, doc_id, sys_ctx)
            deleted_counts[col] = len(rows)

        self._repo.delete_doc("sessions", session_id, sys_ctx)
        deleted_counts["sessions"] = 1
        return deleted_counts
