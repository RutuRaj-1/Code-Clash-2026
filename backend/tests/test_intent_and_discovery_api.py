"""Tests for AI intent extraction (Sarvam/Gemini/fallback) and unified discovery."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import discovery as discovery_api
from app.config import Settings
from app.main import app
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.services.discovery_service import UnifiedDiscoveryService
from app.services.intent_service import IntentExtractionService


class _MockResponse:
    def __init__(self, status_code: int, payload: Dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> Dict[str, Any]:
        return self._payload


class _MockAsyncClient:
    def __init__(self, responses: list[Any]) -> None:
        self._responses = list(responses)
        self.calls: list[str] = []

    async def post(self, url: str, **kwargs: Any) -> _MockResponse:
        self.calls.append(url)
        nxt = self._responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


def _create_session(client: TestClient, locale: str = "mr-IN") -> tuple[str, str]:
    r = client.post("/api/v1/sessions", json={"locale": locale, "consent_accepted": True})
    assert r.status_code == 201
    d = r.json()
    return d["session"]["session_id"], d["guest_token"]


def test_discovery_requires_session() -> None:
    client = TestClient(app)
    r = client.post("/api/v1/discovery/query", json={"query": "pension"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_intent_sarvam_then_gemini_then_deterministic_fallback() -> None:
    # 1. Sarvam succeeds
    sarvam_json = json.dumps(
        {
            "classification": "COMBINED_NEED",
            "sectors": ["social_welfare"],
            "jurisdiction_state": "MH",
            "beneficiary_types": ["senior_citizen"],
            "keywords": ["pension", "income", "certificate"],
            "potential_facts": [
                {"fact_key": "state_of_residence", "value": "MH", "confidence": "high"}
            ],
            "missing_information": ["age"],
            "clarifying_question": None,
        }
    )
    mock1 = _MockAsyncClient(
        [_MockResponse(200, {"choices": [{"message": {"content": sarvam_json}}]})]
    )
    svc1 = IntentExtractionService(
        Settings(sarvam_api_key="k1", gemini_api_key="k2"),
        http_client=mock1,  # type: ignore[arg-type]
    )
    res1 = await svc1.extract("मला महाराष्ट्र ज्येष्ठ नागरिक पेन्शन आणि उत्पन्नाचा दाखला हवा आहे", "mr-IN")
    assert res1.provider_used == "sarvam"
    assert res1.classification == "COMBINED_NEED"
    assert res1.sectors == ["social_welfare"]
    assert res1.potential_facts[0].explicit_confirmation is False

    # 2. Sarvam times out -> Gemini succeeds
    gemini_json = json.dumps(
        {
            "classification": "SCHEME_DISCOVERY",
            "sectors": ["energy_ev"],
            "jurisdiction_state": "ALL",
            "beneficiary_types": ["household"],
            "keywords": ["solar", "rooftop"],
            "potential_facts": [],
            "missing_information": [],
        }
    )
    mock2 = _MockAsyncClient(
        [
            httpx.ReadTimeout("timeout"),
            _MockResponse(
                200,
                {"candidates": [{"content": {"parts": [{"text": gemini_json}]}}]},
            ),
        ]
    )
    svc2 = IntentExtractionService(
        Settings(sarvam_api_key="k1", gemini_api_key="k2"),
        http_client=mock2,  # type: ignore[arg-type]
    )
    res2 = await svc2.extract("I want rooftop solar subsidy", "en-IN")
    assert res2.provider_used == "gemini"
    assert res2.sectors == ["energy_ev"]

    # 3. Both fail -> Deterministic fallback classifies mixed Hindi-English accurately
    mock3 = _MockAsyncClient([httpx.ReadTimeout("t1"), _MockResponse(429, {})])
    svc3 = IntentExtractionService(
        Settings(sarvam_api_key="k1", gemini_api_key="k2"),
        http_client=mock3,  # type: ignore[arg-type]
    )
    res3 = await svc3.extract("मुझे Maharashtra में senior citizen pension योजना चाहिए", "hi-IN")
    assert res3.provider_used == "deterministic_fallback"
    assert res3.classification == "SCHEME_DISCOVERY"
    assert "social_welfare" in res3.sectors
    assert res3.jurisdiction_state == "MH"
    assert res3.provider_error is not None

    # 4. Vague input -> UNCLEAR
    res4 = await svc3.extract("help", "en-IN") if False else IntentExtractionService(Settings())._fallback.extract("help")
    assert res4.classification == "UNCLEAR"
    assert res4.clarifying_question is not None


def test_unified_discovery_grounded_with_isolated_synthetic_and_draft_isolation() -> None:
    repo = FirestoreRepository()
    db = repo._client()
    now = datetime.now(timezone.utc)
    future = now + timedelta(days=30)

    # Seed isolated synthetic published scheme, draft scheme, published service, source, and edge
    db.collection("sources").document("src_syn_1").set(
        {
            "source_id": "src_syn_1",
            "authority": "Govt of Maharashtra (Synthetic)",
            "official_url": "https://maharashtra.gov.in/synthetic-pension",
            "is_synthetic": True,
        }
    )
    db.collection("schemes").document("sch_syn_pension").set(
        {
            "scheme_id": "sch_syn_pension",
            "canonical_slug": "synthetic-senior-pension-mh",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Synthetic Senior Pension", "mr-IN": "नमुना ज्येष्ठ पेन्शन"}},
            "short_description": {"translations": {"en-IN": "Monthly pension for senior citizens in Maharashtra."}},
            "jurisdiction": {"level": "state", "state_code": "MH"},
            "beneficiaries": ["senior_citizen"],
            "source_ids": ["src_syn_1"],
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "ver_1",
            "decision_id": "dec_1",
            "review_hash": "hash_1",
            "visible_until": future,
            "verified_fields": ["title", "short_description", "jurisdiction", "beneficiaries"],
            "is_synthetic": True,
        }
    )
    db.collection("schemes").document("sch_syn_draft").set(
        {
            "scheme_id": "sch_syn_draft",
            "canonical_slug": "draft-pension-hidden",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Draft Hidden Pension"}},
            "lifecycle_status": "DRAFT",
            "is_synthetic": True,
        }
    )
    db.collection("services").document("svc_syn_income").set(
        {
            "service_id": "svc_syn_income",
            "canonical_slug": "synthetic-income-certificate",
            "service_category": "certificates",
            "title": {"translations": {"en-IN": "Income Certificate Service"}},
            "purpose": {"translations": {"en-IN": "Official income certificate issuance"}},
            "source_ids": ["src_syn_1"],
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sver_1",
            "decision_id": "sdec_1",
            "review_hash": "shash_1",
            "visible_until": future,
            "verified_fields": ["title", "purpose"],
            "is_synthetic": True,
        }
    )
    db.collection("prerequisite_edges").document("edge_syn_1").set(
        {"scheme_id": "sch_syn_pension", "service_id": "svc_syn_income", "is_synthetic": True}
    )

    client = TestClient(app)
    session_id, token = _create_session(client, locale="mr-IN")

    # A. Default production API (allow_synthetic_in_tests=False) hides synthetic & DRAFT -> EMPTY_CATALOGUE
    app.dependency_overrides[discovery_api._get_intent_service] = lambda: IntentExtractionService(
        Settings(sarvam_api_key="", gemini_api_key="")
    )
    try:
        r_empty = client.post(
            "/api/v1/discovery/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "query": "Maharashtra senior citizen pension"},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["status"] == "EMPTY_CATALOGUE"
        assert r_empty.json()["schemes"] == []

        # B. Isolated synthetic discovery service (reading raw emulator docs in test-only mode)
        class _TestSyntheticRepo(FirestoreRepository):
            def query_docs(self, collection: str, ctx: Any, filters: Any = None, limit: int = 50) -> list[dict[str, Any]]:
                return [
                    {**snap.to_dict(), "id": snap.id}
                    for snap in db.collection(collection).limit(limit).stream()
                ]

            def get_doc(self, collection: str, doc_id: str, ctx: Any) -> dict[str, Any] | None:
                snap = db.collection(collection).document(doc_id).get()
                return {**snap.to_dict(), "id": snap.id} if snap.exists else None

        app.dependency_overrides[discovery_api._get_discovery_service] = lambda: UnifiedDiscoveryService(
            _TestSyntheticRepo(), allow_synthetic_in_tests=True
        )
        r_match = client.post(
            "/api/v1/discovery/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "query": "Maharashtra senior citizen pension"},
        )
        assert r_match.status_code == 200
        body = r_match.json()
        assert body["status"] == "MATCHES_FOUND"
        scheme_ids = [s["record_id"] for s in body["schemes"]]
        service_ids = [s["record_id"] for s in body["services"]]
        assert "sch_syn_pension" in scheme_ids
        assert "sch_syn_draft" not in scheme_ids
        assert "svc_syn_income" in service_ids
        assert body["schemes"][0]["official_urls"] == ["https://maharashtra.gov.in/synthetic-pension"]
        assert body["schemes"][0]["verification_status"] == "REVIEWED"

        # C. Unclear query -> NEEDS_CLARIFICATION
        r_unclear = client.post(
            "/api/v1/discovery/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "query": "help"},
        )
        assert r_unclear.status_code == 200
        assert r_unclear.json()["status"] == "NEEDS_CLARIFICATION"
        assert r_unclear.json()["clarification_prompt"]
    finally:
        app.dependency_overrides.clear()
