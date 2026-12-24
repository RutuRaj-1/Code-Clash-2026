"""Tests for multimodal document intelligence, magic bytes, PII redaction, and confirmation."""

from __future__ import annotations

import json
from typing import Any, Dict

import httpx
from fastapi.testclient import TestClient

from app.api.v1 import documents as docs_api
from app.config import Settings
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.services.document_intelligence_service import DocumentIntelligenceService


class _MockResponse:
    def __init__(self, status_code: int, payload: Dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> Dict[str, Any]:
        return self._payload


class _MockAsyncClient:
    def __init__(self, resp_or_exc: Any) -> None:
        self._item = resp_or_exc

    async def post(self, url: str, **kwargs: Any) -> _MockResponse:
        if isinstance(self._item, Exception):
            raise self._item
        return self._item


def _session(client: TestClient) -> tuple[str, str]:
    r = client.post("/api/v1/sessions", json={"locale": "mr-IN", "consent_accepted": True})
    assert r.status_code == 201
    return r.json()["session"]["session_id"], r.json()["guest_token"]


def test_documents_require_session_and_validate_magic_bytes_and_size() -> None:
    client = TestClient(app)
    assert (
        client.post(
            "/api/v1/documents/analyze",
            files={"file": ("doc.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        ).status_code
        == 401
    )

    sid, tok = _session(client)

    # Spoofed PNG magic bytes -> 415
    r_spoof = client.post(
        "/api/v1/documents/analyze",
        headers={"Authorization": f"Bearer {tok}", "X-Session-Id": sid},
        files={"file": ("fake.png", b"not-a-real-png", "image/png")},
    )
    assert r_spoof.status_code == 415

    # Oversized upload -> 413
    svc_small = DocumentIntelligenceService(
        Settings(gemini_api_key="k", document_max_upload_bytes=1024)
    )
    app.dependency_overrides[docs_api._get_doc_service] = lambda: svc_small
    try:
        r_big = client.post(
            "/api/v1/documents/analyze",
            headers={"Authorization": f"Bearer {tok}", "X-Session-Id": sid},
            files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * 1030, "image/png")},
        )
        assert r_big.status_code == 413
    finally:
        app.dependency_overrides.clear()


def test_analyze_messy_photo_pii_redaction_and_fact_confirmation() -> None:
    client = TestClient(app)
    sid, tok = _session(client)
    repo = FirestoreRepository()

    # 1. Messy unreadable image
    messy_payload = json.dumps(
        {
            "document_type": "unreadable",
            "readability": "unreadable",
            "recapture_guidance": "Photo is blurry. Place document on a flat surface in bright light.",
            "summary_explanation": "Image could not be read clearly.",
            "relevant_text_excerpt": "",
            "scheme_or_service_mentions": [],
            "extracted_dates": [],
            "extracted_requirements": [],
            "candidate_facts": [],
        }
    )
    svc_messy = DocumentIntelligenceService(
        Settings(gemini_api_key="k"),
        repo=repo,
        http_client=_MockAsyncClient(
            _MockResponse(200, {"candidates": [{"content": {"parts": [{"text": messy_payload}]}}]})
        ),  # type: ignore[arg-type]
    )
    app.dependency_overrides[docs_api._get_doc_service] = lambda: svc_messy
    try:
        r_messy = client.post(
            "/api/v1/documents/analyze",
            headers={"Authorization": f"Bearer {tok}", "X-Session-Id": sid},
            files={"file": ("blurry.jpg", b"\xff\xd8\xff\xe0blurry-jpeg", "image/jpeg")},
        )
        assert r_messy.status_code == 200
        assert r_messy.json()["readability"] == "unreadable"
        assert "flat surface" in r_messy.json()["recapture_guidance"]
    finally:
        app.dependency_overrides.clear()

    # 2. Clear synthetic notice with Aadhaar/PAN-like numbers -> masked, unconfirmed, unverified
    clear_payload = json.dumps(
        {
            "document_type": "synthetic_income_notice",
            "readability": "clear",
            "summary_explanation": "Synthetic sample notice mentioning Maharashtra Income Certificate.",
            "relevant_text_excerpt": "Applicant ID 1234 5678 9012 PAN ABCDE1234F Income 180000",
            "scheme_or_service_mentions": ["Income Certificate"],
            "extracted_dates": [{"label": "Valid Until", "value": "2027-03-31", "confidence": "high"}],
            "extracted_requirements": [{"label": "State", "value": "MH", "confidence": "high"}],
            "candidate_facts": [
                {"fact_key": "annual_income_inr", "value": 180000, "value_type": "number", "confidence": "high"}
            ],
        }
    )
    svc_clear = DocumentIntelligenceService(
        Settings(gemini_api_key="k"),
        repo=repo,
        http_client=_MockAsyncClient(
            _MockResponse(200, {"candidates": [{"content": {"parts": [{"text": clear_payload}]}}]})
        ),  # type: ignore[arg-type]
    )
    app.dependency_overrides[docs_api._get_doc_service] = lambda: svc_clear
    try:
        r_clear = client.post(
            "/api/v1/documents/analyze",
            headers={"Authorization": f"Bearer {tok}", "X-Session-Id": sid},
            files={"file": ("sample.png", b"\x89PNG\r\n\x1a\nsynthetic", "image/png")},
        )
        assert r_clear.status_code == 200
        body = r_clear.json()
        assert "1234 5678 9012" not in body["relevant_text_excerpt"]
        assert "ABCDE1234F" not in body["relevant_text_excerpt"]
        assert "[REDACTED_ID]" in body["relevant_text_excerpt"]
        assert body["extracted_dates"][0]["verified_against_catalogue"] is False
        assert body["candidate_facts"][0]["explicit_confirmation"] is False
    finally:
        app.dependency_overrides.clear()

    # 3. Confirming extracted facts requires explicit_confirmation=True
    r_bad_conf = client.post(
        "/api/v1/documents/confirm",
        headers={"Authorization": f"Bearer {tok}"},
        json={
            "session_id": sid,
            "facts": [{"fact_key": "annual_income_inr", "value": 180000, "value_type": "number"}],
            "explicit_confirmation": False,
        },
    )
    assert r_bad_conf.status_code == 400

    r_ok_conf = client.post(
        "/api/v1/documents/confirm",
        headers={"Authorization": f"Bearer {tok}"},
        json={
            "session_id": sid,
            "facts": [{"fact_key": "annual_income_inr", "value": 180000, "value_type": "number"}],
            "explicit_confirmation": True,
        },
    )
    assert r_ok_conf.status_code == 200
    assert r_ok_conf.json()["confirmed_facts"][0]["provenance"] == "ocr_confirmed"


def test_pdf_fallback_when_gemini_times_out() -> None:
    import io
    from pypdf import PdfWriter

    buf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buf)
    pdf_bytes = buf.getvalue()

    client = TestClient(app)
    sid, tok = _session(client)
    svc_timeout = DocumentIntelligenceService(
        Settings(gemini_api_key="k"),
        http_client=_MockAsyncClient(httpx.ReadTimeout("timeout")),  # type: ignore[arg-type]
    )
    app.dependency_overrides[docs_api._get_doc_service] = lambda: svc_timeout
    try:
        r_pdf = client.post(
            "/api/v1/documents/analyze",
            headers={"Authorization": f"Bearer {tok}", "X-Session-Id": sid},
            files={"file": ("notice.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_pdf.status_code == 200
        assert r_pdf.json()["provider_used"] == "pypdf_fallback"
        assert r_pdf.json()["provider_error"] == "gemini:ReadTimeout"
    finally:
        app.dependency_overrides.clear()
