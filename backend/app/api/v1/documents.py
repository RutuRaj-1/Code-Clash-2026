"""Session-protected multimodal document analysis & fact confirmation APIs."""

from __future__ import annotations

from typing import Any, List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.config import get_settings
from app.repositories.firestore_repo import FirestoreRepository
from app.services.document_intelligence_service import (
    DocumentAnalysisResponse,
    DocumentIntelligenceService,
)
from app.services.eligibility_service import (
    EligibilityService,
    EligibilitySummaryResponse,
    FactConfirmRequest,
)
from app.services.session_service import GuestSessionService

router = APIRouter(prefix="/documents", tags=["documents"])


class ConfirmedDocFactInput(BaseModel):
    fact_key: str = Field(..., min_length=2, max_length=100)
    value: Any
    value_type: Literal["string", "number", "boolean", "date", "list"] = "string"


class DocumentConfirmRequest(BaseModel):
    session_id: Optional[str] = None
    facts: List[ConfirmedDocFactInput] = Field(..., min_length=1, max_length=20)
    explicit_confirmation: bool = True


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_doc_service() -> DocumentIntelligenceService:
    return DocumentIntelligenceService(get_settings(), repo=FirestoreRepository())


def _get_elig_service() -> EligibilityService:
    return EligibilityService(FirestoreRepository(), allow_synthetic_in_tests=False)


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
            detail="Active session_id is required for document intelligence.",
        )
    return sid


@router.post("/analyze", response_model=DocumentAnalysisResponse)
async def analyze_document(
    file: UploadFile = File(...),
    session_id: Optional[str] = Form(default=None),
    locale: Optional[str] = Form(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    doc_svc: DocumentIntelligenceService = Depends(_get_doc_service),
) -> DocumentAnalysisResponse:
    """Analyze a public notice, form, or synthetic sample ephemerally without storing raw files."""
    sid = _require_sid(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    data = await file.read()
    try:
        return await doc_svc.analyze(
            session_id=session.session_id,
            file_bytes=data,
            content_type=file.content_type,
            locale=locale or session.locale,
        )
    finally:
        await file.close()


@router.post("/confirm", response_model=EligibilitySummaryResponse)
def confirm_document_extractions(
    req: DocumentConfirmRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    elig_svc: EligibilityService = Depends(_get_elig_service),
) -> EligibilitySummaryResponse:
    """Confirm citizen-reviewed document facts (provenance=ocr_confirmed) and recompute eligibility."""
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    if not req.explicit_confirmation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Extracted document facts require explicit citizen confirmation.",
        )

    latest: Optional[EligibilitySummaryResponse] = None
    for item in req.facts:
        latest = elig_svc.confirm_fact(
            session,
            FactConfirmRequest(
                session_id=session.session_id,
                fact_key=item.fact_key,
                value=item.value,
                value_type=item.value_type,
                provenance="ocr_confirmed",
                explicit_confirmation=True,
            ),
        )
    assert latest is not None
    return latest
