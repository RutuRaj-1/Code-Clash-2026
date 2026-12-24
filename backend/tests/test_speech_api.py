"""Mocked unit and API tests for session-protected Sarvam AI speech endpoints."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Dict

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import speech as speech_api
from app.config import Settings
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.services.speech_service import SarvamSpeechService


class _MockResponse:
    def __init__(self, status_code: int, payload: Dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> Dict[str, Any]:
        return self._payload


class _MockAsyncClient:
    def __init__(
        self,
        *,
        status_code: int = 200,
        payload: Dict[str, Any] | None = None,
        exc: Exception | None = None,
    ) -> None:
        self.status_code = status_code
        self.payload = payload or {}
        self.exc = exc
        self.last_url: str = ""
        self.last_headers: Dict[str, str] = {}
        self.last_data: Dict[str, Any] = {}
        self.last_json: Dict[str, Any] = {}

    async def post(self, url: str, **kwargs: Any) -> _MockResponse:
        self.last_url = url
        self.last_headers = dict(kwargs.get("headers") or {})
        self.last_data = dict(kwargs.get("data") or {})
        self.last_json = dict(kwargs.get("json") or {})
        if self.exc is not None:
            raise self.exc
        return _MockResponse(self.status_code, self.payload)


def _create_guest_session(client: TestClient, locale: str = "hi-IN") -> tuple[str, str]:
    resp = client.post(
        "/api/v1/sessions",
        json={"locale": locale, "consent_accepted": True},
    )
    assert resp.status_code == 201
    data = resp.json()
    return data["session"]["session_id"], data["guest_token"]


def _test_settings(**overrides: Any) -> Settings:
    base = {
        "sarvam_api_key": "test-sarvam-key",
        "speech_max_audio_bytes": 1024,
        "speech_max_duration_seconds": 30,
        "speech_max_tts_chars": 500,
    }
    base.update(overrides)
    return Settings(**base)


def test_speech_endpoints_require_valid_session() -> None:
    client = TestClient(app)
    r_stt = client.post(
        "/api/v1/speech/transcribe",
        files={"file": ("clip.webm", b"dummy-audio", "audio/webm")},
    )
    assert r_stt.status_code == 401

    r_tts = client.post(
        "/api/v1/speech/synthesize",
        json={"session_id": "sess_missing", "text": "Hello"},
    )
    assert r_tts.status_code == 401


def test_transcribe_success_codemix_and_ephemeral(tmp_path: Path) -> None:
    client = TestClient(app)
    session_id, token = _create_guest_session(client, locale="mr-IN")

    mock_http = _MockAsyncClient(
        status_code=200,
        payload={
            "request_id": "req_1",
            "transcript": "मला senior citizen pension साठी अर्ज करायचा आहे",
            "language_code": "mr-IN",
        },
    )
    svc = SarvamSpeechService(_test_settings(), http_client=mock_http)  # type: ignore[arg-type]
    app.dependency_overrides[speech_api._get_speech_service] = lambda: svc
    try:
        resp = client.post(
            "/api/v1/speech/transcribe",
            headers={"Authorization": f"Bearer {token}"},
            data={"session_id": session_id, "mode": "codemix", "duration_seconds": "4.5"},
            files={"file": ("voice.webm", b"RIFF-fake-opus-bytes", "audio/webm;codecs=opus")},
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 200
    body = resp.json()
    assert body["transcript"] == "मला senior citizen pension साठी अर्ज करायचा आहे"
    assert body["language_code"] == "mr-IN"
    assert body["mode"] == "codemix"
    assert body["model"] == "saaras:v4"
    assert body["empty_audio_or_noise"] is False
    assert mock_http.last_headers["api-subscription-key"] == "test-sarvam-key"
    assert mock_http.last_data["model"] == "saaras:v4"
    assert mock_http.last_data["mode"] == "codemix"
    assert list(tmp_path.iterdir()) == []


def test_transcribe_empty_noise_transcript_flags_gracefully() -> None:
    client = TestClient(app)
    session_id, token = _create_guest_session(client, locale="hi-IN")
    mock_http = _MockAsyncClient(
        status_code=200,
        payload={"transcript": "   ", "language_code": "hi-IN"},
    )
    svc = SarvamSpeechService(_test_settings(), http_client=mock_http)  # type: ignore[arg-type]
    app.dependency_overrides[speech_api._get_speech_service] = lambda: svc
    try:
        resp = client.post(
            "/api/v1/speech/transcribe",
            headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
            files={"file": ("noise.ogg", b"ogg-bytes", "audio/ogg")},
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.json()["empty_audio_or_noise"] is True
    assert resp.json()["transcript"] == ""


def test_transcribe_validation_and_provider_errors() -> None:
    client = TestClient(app)
    session_id, token = _create_guest_session(client, locale="en-IN")

    # 1. Oversized upload -> 413
    svc_ok = SarvamSpeechService(_test_settings(speech_max_audio_bytes=1024))
    app.dependency_overrides[speech_api._get_speech_service] = lambda: svc_ok
    try:
        r_big = client.post(
            "/api/v1/speech/transcribe",
            headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
            files={"file": ("big.webm", b"A" * 1025, "audio/webm")},
        )
        assert r_big.status_code == 413

        # 2. Duration > 30s -> 400
        r_long = client.post(
            "/api/v1/speech/transcribe",
            headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
            data={"duration_seconds": "35"},
            files={"file": ("long.webm", b"1234", "audio/webm")},
        )
        assert r_long.status_code == 400

        # 3. Unsupported format -> 415
        r_mime = client.post(
            "/api/v1/speech/transcribe",
            headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
            files={"file": ("bad.txt", b"1234", "text/plain")},
        )
        assert r_mime.status_code == 415
    finally:
        app.dependency_overrides.clear()

    # 4. Rate limit (429) & Timeout (504) & Missing API key (503)
    for mock_client, expected_status in [
        (_MockAsyncClient(status_code=429, payload={"error": "rate limit"}), 429),
        (_MockAsyncClient(exc=httpx.ReadTimeout("timeout")), 504),
    ]:
        svc_err = SarvamSpeechService(_test_settings(), http_client=mock_client)  # type: ignore[arg-type]
        app.dependency_overrides[speech_api._get_speech_service] = lambda: svc_err
        try:
            r_err = client.post(
                "/api/v1/speech/transcribe",
                headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
                files={"file": ("ok.webm", b"1234", "audio/webm")},
            )
            assert r_err.status_code == expected_status
        finally:
            app.dependency_overrides.clear()

    svc_nokey = SarvamSpeechService(_test_settings(sarvam_api_key=""))
    app.dependency_overrides[speech_api._get_speech_service] = lambda: svc_nokey
    try:
        r_nokey = client.post(
            "/api/v1/speech/synthesize",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "text": "Hello citizen"},
        )
        assert r_nokey.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_synthesize_success_compressed_mp3() -> None:
    client = TestClient(app)
    session_id, token = _create_guest_session(client, locale="hi-IN")
    fake_mp3_b64 = base64.b64encode(b"ID3-fake-mp3").decode("ascii")

    mock_http = _MockAsyncClient(
        status_code=200,
        payload={"request_id": "req_tts", "audios": [fake_mp3_b64]},
    )
    svc = SarvamSpeechService(_test_settings(), http_client=mock_http)  # type: ignore[arg-type]
    app.dependency_overrides[speech_api._get_speech_service] = lambda: svc
    try:
        resp = client.post(
            "/api/v1/speech/synthesize",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "session_id": session_id,
                "text": "नमस्ते, आपका स्वागत है।",
                "output_audio_codec": "mp3",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 200
    body = resp.json()
    assert body["audio_base64"] == fake_mp3_b64
    assert body["mime_type"] == "audio/mpeg"
    assert body["language_code"] == "hi-IN"
    assert body["model"] == "bulbul:v3"
    assert mock_http.last_json["target_language_code"] == "hi-IN"
    assert mock_http.last_json["output_audio_codec"] == "mp3"
