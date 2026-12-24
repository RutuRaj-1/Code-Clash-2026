"""Tests for personalized shortlist, scheme/service details, selection, and comparison."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from app.api.v1 import catalogue as catalogue_api
from app.api.v1 import shortlist as shortlist_api
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.services.shortlist_service import ShortlistAndDetailService


def test_shortlist_details_selection_and_compare_isolated() -> None:
    client = TestClient(app)
    assert client.get("/api/v1/shortlist").status_code == 401

    r_sess = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    assert r_sess.status_code == 201
    session_id = r_sess.json()["session"]["session_id"]
    token = r_sess.json()["guest_token"]

    repo = FirestoreRepository()
    db = repo._client()
    future = datetime.now(timezone.utc) + timedelta(days=30)

    db.collection("sources").document("src_sl_1").set(
        {
            "source_id": "src_sl_1",
            "authority": "Govt of Maharashtra",
            "official_url": "https://maharashtra.gov.in/sl",
            "verification_status": "APPROVED",
        }
    )
    db.collection("services").document("svc_sl_1").set(
        {
            "service_id": "svc_sl_1",
            "canonical_slug": "syn-income-cert",
            "service_category": "certificates",
            "department": "Revenue Department",
            "title": {"translations": {"en-IN": "Income Certificate"}},
            "purpose": {"translations": {"en-IN": "Certifies annual household income."}},
            "fees": {"amount_status": "published", "amount_inr": 33.6},
            "processing_time": {"days_min": 7, "days_max": 15},
            "official_channels": ["official_portal"],
            "source_ids": ["src_sl_1"],
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sver_sl_1",
            "decision_id": "sd1",
            "review_hash": "sh1",
            "visible_until": future,
            "verified_fields": ["title", "purpose", "department", "fees", "processing_time", "official_channels"],
            "is_synthetic": True,
        }
    )
    db.collection("schemes").document("sch_sl_1").set(
        {
            "scheme_id": "sch_sl_1",
            "canonical_slug": "syn-shravan",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Shravan Bal Seva"}},
            "short_description": {"translations": {"en-IN": "Monthly pension for senior citizens."}},
            "benefit": {"benefit_type": "cash_transfer", "amount_status": "published", "amount_inr": 1500},
            "source_ids": ["src_sl_1"],
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "ver_sl_1",
            "active_version_number": 1,
            "decision_id": "d1",
            "review_hash": "h1",
            "visible_until": future,
            "verified_fields": ["title", "short_description", "benefit"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("ver_sl_1").set(
        {
            "scheme_version_id": "ver_sl_1",
            "scheme_id": "sch_sl_1",
            "eligibility_rules": {
                "rule_id": "r_age",
                "operator": "GTE",
                "fact_key": "age",
                "value": 65,
            },
        }
    )
    db.collection("schemes").document("sch_sl_draft").set(
        {
            "scheme_id": "sch_sl_draft",
            "canonical_slug": "draft-hidden",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Draft Hidden"}},
            "lifecycle_status": "DRAFT",
            "is_synthetic": True,
        }
    )
    db.collection("prerequisite_edges").document("edge_sl_1").set(
        {"scheme_id": "sch_sl_1", "service_id": "svc_sl_1"}
    )

    # 1. Production detail endpoint hides DRAFT & synthetic -> 404
    assert client.get("/api/v1/catalogue/schemes/sch_sl_draft").status_code == 404
    assert client.get("/api/v1/catalogue/schemes/sch_sl_1").status_code == 404

    class _TestRepo(FirestoreRepository):
        def query_docs(self, collection: str, ctx: Any, filters: Any = None, limit: int = 50) -> list[dict[str, Any]]:
            if collection in ("schemes", "scheme_versions", "services", "service_versions", "sources", "prerequisite_edges"):
                return [{**s.to_dict(), "id": s.id} for s in db.collection(collection).limit(limit).stream()]
            return super().query_docs(collection, ctx, filters=filters, limit=limit)

        def get_doc(self, collection: str, doc_id: str, ctx: Any) -> dict[str, Any] | None:
            if collection in ("schemes", "scheme_versions", "services", "service_versions", "sources", "prerequisite_edges"):
                snap = db.collection(collection).document(doc_id).get()
                return {**snap.to_dict(), "id": snap.id} if snap.exists else None
            return super().get_doc(collection, doc_id, ctx)

    test_svc = ShortlistAndDetailService(_TestRepo(), allow_synthetic_in_tests=True)
    app.dependency_overrides[shortlist_api._get_shortlist_service] = lambda: test_svc
    app.dependency_overrides[catalogue_api._get_detail_service] = lambda: test_svc
    try:
        # 2. Shortlist groups into MORE_INFORMATION_REQUIRED before age is confirmed
        r_sl = client.get(
            f"/api/v1/shortlist?session_id={session_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r_sl.status_code == 200
        groups = r_sl.json()["groups"]
        more_info = {item["scheme_id"]: item for item in groups["MORE_INFORMATION_REQUIRED"]}
        assert "sch_sl_1" in more_info
        assert more_info["sch_sl_1"]["linked_service_ids"] == ["svc_sl_1"]

        # 3. Scheme detail returns benefit, linked service, sources, and version ID; DRAFT still 404
        assert client.get("/api/v1/catalogue/schemes/sch_sl_draft").status_code == 404
        r_det = client.get(
            "/api/v1/catalogue/schemes/sch_sl_1",
            headers={"Authorization": f"Bearer {token}", "X-Session-Id": session_id},
        )
        assert r_det.status_code == 200
        det = r_det.json()
        assert det["benefit"]["amount_inr"] == 1500
        assert det["linked_services"][0]["service_id"] == "svc_sl_1"
        assert det["sources"][0]["official_url"] == "https://maharashtra.gov.in/sl"
        assert det["active_version_id"] == "ver_sl_1"

        # 4. Service detail returns fees & processing time
        r_sv = client.get("/api/v1/catalogue/services/svc_sl_1")
        assert r_sv.status_code == 200
        assert r_sv.json()["fees"]["amount_inr"] == 33.6

        # 5. Select scheme persists on session
        r_sel = client.post(
            "/api/v1/shortlist/select",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "scheme_id": "sch_sl_1"},
        )
        assert r_sel.status_code == 200
        r_get_sess = client.get(
            f"/api/v1/sessions/{session_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r_get_sess.json()["selected_scheme_id"] == "sch_sl_1"
        assert r_get_sess.json()["selected_scheme_version_id"] == "ver_sl_1"

        # 6. Compare up to 3 schemes (4 schemes rejected with 422)
        r_cmp = client.post(
            "/api/v1/shortlist/compare",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "scheme_ids": ["sch_sl_1"]},
        )
        assert r_cmp.status_code == 200
        assert len(r_cmp.json()) == 1

        r_cmp_4 = client.post(
            "/api/v1/shortlist/compare",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "scheme_ids": ["a", "b", "c", "d"]},
        )
        assert r_cmp_4.status_code == 422
    finally:
        app.dependency_overrides.clear()
