"""Session-protected Sarvam AI speech endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status

from app.config import get_settings
from app.repositories.firestore_repo import FirestoreRepository
from app.services.session_service import GuestSessionService
from app.services.speech_service import (
    SarvamSpeechService,
    SynthesizeRequest,
    SynthesizeResponse,
    TranscribeResponse,
)

router = APIRouter(prefix="/speech", tags=["speech"])


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_speech_service() -> SarvamSpeechService:
    return SarvamSpeechService(get_settings())


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_speech(
    file: UploadFile = File(...),
    session_id: Optional[str] = Form(default=None),
    language_code: Optional[str] = Form(default=None),
    mode: str = Form(default="codemix"),
    duration_seconds: Optional[float] = Form(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    speech_svc: SarvamSpeechService = Depends(_get_speech_service),
) -> TranscribeResponse:
    """Transcribe citizen voice input ephemerally using an active guest session."""
    resolved_session_id = session_id or x_session_id
    if not resolved_session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required for speech transcription.",
        )

    session, _ = session_svc.authenticate(resolved_session_id, _extract_bearer(authorization))
    audio_bytes = await file.read()
    try:
        return await speech_svc.transcribe(
            audio_bytes=audio_bytes,
            filename=file.filename or "recording.webm",
            content_type=file.content_type,
            language_code=language_code or session.locale,
            mode=mode,
            duration_seconds=duration_seconds,
        )
    finally:
        await file.close()


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize_speech(
    req: SynthesizeRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    speech_svc: SarvamSpeechService = Depends(_get_speech_service),
) -> SynthesizeResponse:
    """Synthesize assistant guidance into spoken audio for an active guest session."""
    resolved_session_id = req.session_id or x_session_id
    if not resolved_session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required for speech synthesis.",
        )

    session, _ = session_svc.authenticate(resolved_session_id, _extract_bearer(authorization))
    return await speech_svc.synthesize(req, fallback_locale=session.locale)
