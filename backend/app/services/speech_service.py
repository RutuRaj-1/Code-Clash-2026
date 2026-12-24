"""Ephemeral server-side Sarvam AI STT and TTS adapters."""

from __future__ import annotations

from typing import FrozenSet, Optional

import httpx
from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.config import Settings

SUPPORTED_SPEECH_LOCALES: FrozenSet[str] = frozenset(
    {"en-IN", "hi-IN", "mr-IN", "bn-IN", "ta-IN", "te-IN", "gu-IN"}
)
SUPPORTED_STT_MODES: FrozenSet[str] = frozenset({"codemix", "transcribe"})
SUPPORTED_AUDIO_MIME_TYPES: FrozenSet[str] = frozenset(
    {
        "audio/webm",
        "audio/ogg",
        "audio/mp4",
        "audio/m4a",
        "audio/x-m4a",
        "audio/mpeg",
        "audio/mp3",
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/flac",
        "audio/aac",
        "audio/amr",
    }
)
CODEC_TO_MIME = {
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "opus": "audio/opus",
    "aac": "audio/aac",
    "flac": "audio/flac",
}


class TranscribeResponse(BaseModel):
    """Structured speech-to-text response."""

    transcript: str
    language_code: str
    mode: str
    provider: str = "sarvam"
    model: str
    empty_audio_or_noise: bool = False


class SynthesizeRequest(BaseModel):
    """Request payload for text-to-speech synthesis."""

    session_id: Optional[str] = None
    text: str = Field(..., min_length=1, max_length=2500)
    language_code: Optional[str] = None
    pace: float = Field(default=1.0, ge=0.5, le=2.0)
    output_audio_codec: str = Field(default="mp3")


class SynthesizeResponse(BaseModel):
    """Structured text-to-speech response with base64 audio."""

    audio_base64: str
    mime_type: str
    language_code: str
    provider: str = "sarvam"
    model: str
    text_char_count: int


def normalize_mime_type(content_type: Optional[str]) -> str:
    """Strip codec parameters (e.g. 'audio/webm;codecs=opus') and lowercase."""
    if not content_type:
        return ""
    return content_type.split(";", 1)[0].strip().lower()


class SarvamSpeechService:
    """Ephemeral Sarvam AI adapter for STT (Saaras v4) and TTS (Bulbul v3)."""

    def __init__(
        self,
        settings: Settings,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._settings = settings
        self._external_client = http_client

    def _require_api_key(self) -> str:
        key = self._settings.sarvam_api_key.strip()
        if not key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Voice service is not configured on this server. Please use text input.",
            )
        return key

    def _validate_locale(self, locale: Optional[str], allow_unknown: bool = False) -> str:
        if not locale:
            return "unknown" if allow_unknown else "en-IN"
        cleaned = locale.strip()
        if allow_unknown and cleaned == "unknown":
            return "unknown"
        if cleaned not in SUPPORTED_SPEECH_LOCALES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported speech locale '{cleaned}'.",
            )
        return cleaned

    def _map_provider_error(self, exc_or_status: int | Exception) -> HTTPException:
        if isinstance(exc_or_status, httpx.TimeoutException):
            return HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Voice service timed out. Please try again or use text input.",
            )
        if isinstance(exc_or_status, httpx.HTTPError):
            return HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Voice service is temporarily unreachable. Please use text input.",
            )
        code = int(exc_or_status)
        if code == 429:
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Voice service rate limit reached. Please wait a moment or type your message.",
            )
        if code == 401 or code == 403:
            return HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Voice provider authentication failed. Please use text input.",
            )
        if code == 400 or code == 422:
            return HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Audio or text could not be processed by the voice service.",
            )
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Voice service returned an unexpected error. Please use text input.",
        )

    async def transcribe(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        content_type: Optional[str],
        language_code: Optional[str] = None,
        mode: str = "codemix",
        duration_seconds: Optional[float] = None,
    ) -> TranscribeResponse:
        """Transcribe ephemeral audio bytes via Sarvam Saaras v4 without persisting audio."""
        api_key = self._require_api_key()

        if not audio_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Audio recording is empty.",
            )
        if len(audio_bytes) > self._settings.speech_max_audio_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"Audio upload exceeds {self._settings.speech_max_audio_bytes} byte limit. "
                    "Please record a shorter message."
                ),
            )
        if (
            duration_seconds is not None
            and duration_seconds > self._settings.speech_max_duration_seconds
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Recording exceeds {self._settings.speech_max_duration_seconds}s limit."
                ),
            )

        mime = normalize_mime_type(content_type)
        if mime not in SUPPORTED_AUDIO_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported audio format '{mime or 'unknown'}'.",
            )

        resolved_locale = self._validate_locale(language_code, allow_unknown=True)
        resolved_mode = mode if mode in SUPPORTED_STT_MODES else "codemix"

        url = f"{self._settings.sarvam_base_url.rstrip('/')}/speech-to-text"
        headers = {"api-subscription-key": api_key}
        form_data = {
            "model": self._settings.sarvam_stt_model,
            "mode": resolved_mode,
            "language_code": resolved_locale,
        }
        files = {"file": (filename or "recording.webm", audio_bytes, mime)}

        try:
            if self._external_client is not None:
                resp = await self._external_client.post(
                    url,
                    headers=headers,
                    data=form_data,
                    files=files,
                    timeout=self._settings.sarvam_timeout_seconds,
                )
            else:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        url,
                        headers=headers,
                        data=form_data,
                        files=files,
                        timeout=self._settings.sarvam_timeout_seconds,
                    )
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            raise self._map_provider_error(exc) from exc

        if resp.status_code != 200:
            raise self._map_provider_error(resp.status_code)

        payload = resp.json()
        transcript = str(payload.get("transcript") or "").strip()
        detected_lang = str(payload.get("language_code") or resolved_locale)

        return TranscribeResponse(
            transcript=transcript,
            language_code=detected_lang,
            mode=resolved_mode,
            model=self._settings.sarvam_stt_model,
            empty_audio_or_noise=(len(transcript) == 0),
        )

    async def synthesize(self, req: SynthesizeRequest, fallback_locale: str) -> SynthesizeResponse:
        """Synthesize text to compressed audio via Sarvam Bulbul v3."""
        api_key = self._require_api_key()
        cleaned_text = req.text.strip()
        if not cleaned_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text to synthesize cannot be empty.",
            )
        if len(cleaned_text) > self._settings.speech_max_tts_chars:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Text exceeds {self._settings.speech_max_tts_chars} character limit.",
            )

        resolved_locale = self._validate_locale(req.language_code or fallback_locale)
        codec = req.output_audio_codec.lower().strip()
        if codec not in CODEC_TO_MIME:
            codec = "mp3"

        url = f"{self._settings.sarvam_base_url.rstrip('/')}/text-to-speech"
        headers = {
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        }
        body = {
            "text": cleaned_text,
            "target_language_code": resolved_locale,
            "model": self._settings.sarvam_tts_model,
            "pace": req.pace,
            "output_audio_codec": codec,
        }

        try:
            if self._external_client is not None:
                resp = await self._external_client.post(
                    url,
                    headers=headers,
                    json=body,
                    timeout=self._settings.sarvam_timeout_seconds,
                )
            else:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        url,
                        headers=headers,
                        json=body,
                        timeout=self._settings.sarvam_timeout_seconds,
                    )
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            raise self._map_provider_error(exc) from exc

        if resp.status_code != 200:
            raise self._map_provider_error(resp.status_code)

        payload = resp.json()
        audios = payload.get("audios") or []
        if not audios or not isinstance(audios[0], str):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Voice provider returned no audio.",
            )

        return SynthesizeResponse(
            audio_base64=audios[0],
            mime_type=CODEC_TO_MIME[codec],
            language_code=resolved_locale,
            model=self._settings.sarvam_tts_model,
            text_char_count=len(cleaned_text),
        )
