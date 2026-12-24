"""End-to-end tests for application planner, readiness gate, follow-up, and helper share."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from app.api.v1 import plans as plans_api
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.services.planner_service import ApplicationPlannerService


def test_end_to_end_planner_readiness_followup_and_helper_share() -> None:
    client = TestClient(app)
    assert client.get("/api/v1/plans/current").status_code == 401

    r_sess = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    sid, tok = r_sess.json()["session"]["session_id"], r_sess.json()["guest_token"]

    repo = FirestoreRepository()
    db = repo._client()
    future = datetime.now(timezone.utc) + timedelta(days=30)

    db.collection("document_types").document("doc_plan_inc").set(
        {
            "doc_type_id": "doc_plan_inc",
            "name": {"translations": {"en-IN": "Income Certificate"}},
            "category": "income",
            "issuing_service_id": "svc_plan_inc",
        }
    )
    db.collection("document_groups").document("grp_plan_1").set(
        {
            "group_id": "grp_plan_1",
            "logic": "ALL",
            "title": {"translations": {"en-IN": "Required Income Proof"}},
            "members": [{"doc_type_id": "doc_plan_inc", "is_mandatory": True}],
        }
    )
    db.collection("services").document("svc_plan_inc").set(
        {
            "service_id": "svc_plan_inc",
            "canonical_slug": "plan-income-svc",
            "service_category": "issuance",
            "title": {"translations": {"en-IN": "Obtain Income Certificate"}},
            "official_channels": ["official_portal"],
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sver_plan_1",
            "decision_id": "sd1",
            "review_hash": "sh1",
            "visible_until": future,
            "verified_fields": ["title", "official_channels"],
            "is_synthetic": True,
        }
    )
    db.collection("schemes").document("sch_plan_1").set(
        {
            "scheme_id": "sch_plan_1",
            "canonical_slug": "plan-pension-1",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Shravan Bal Plan"}},
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "ver_plan_1",
            "decision_id": "d1",
            "review_hash": "h1",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("ver_plan_1").set(
        {
            "scheme_version_id": "ver_plan_1",
            "scheme_id": "sch_plan_1",
            "required_doc_group_ids": ["grp_plan_1"],
            "application_steps": [
                {
                    "step_number": 1,
                    "step_id": "step_portal",
                    "title": {"translations": {"en-IN": "Submit on Aaple Sarkar"}},
                    "description": {"translations": {"en-IN": "Fill the official online form."}},
                    "channel": "official_portal",
                    "portal_url": "https://aaplesarkar.mahaonline.gov.in/",
                }
            ],
        }
    )

    class _TestRepo(FirestoreRepository):
        def query_docs(self, collection: str, ctx: Any, filters: Any = None, limit: int = 50) -> list[dict[str, Any]]:
            if collection in ("schemes", "scheme_versions", "services", "service_versions", "document_types", "document_groups", "prerequisite_edges"):
                return [{**s.to_dict(), "id": s.id} for s in db.collection(collection).limit(limit).stream()]
            return super().query_docs(collection, ctx, filters=filters, limit=limit)

        def get_doc(self, collection: str, doc_id: str, ctx: Any) -> dict[str, Any] | None:
            if collection in ("schemes", "scheme_versions", "services", "service_versions", "document_types", "document_groups", "prerequisite_edges"):
                snap = db.collection(collection).document(doc_id).get()
                return {**snap.to_dict(), "id": snap.id} if snap.exists else None
            return super().get_doc(collection, doc_id, ctx)

    app.dependency_overrides[plans_api._get_planner_service] = lambda: ApplicationPlannerService(
        _TestRepo(), allow_synthetic_in_tests=True
    )
    try:
        # 1. Generate plan -> Step 1 is prerequisite service, Step 2 (portal) is BLOCKED
        r_gen = client.post(
            "/api/v1/plans/generate",
            headers={"Authorization": f"Bearer {tok}"},
            json={"session_id": sid, "target_type": "scheme", "target_id": "sch_plan_1"},
        )
        assert r_gen.status_code == 200
        b = r_gen.json()
        assert b["ready_for_submission"] is False
        assert len(b["tasks"]) == 2
        t_prereq, t_portal = b["tasks"][0], b["tasks"][1]
        assert t_prereq["status"] == "PENDING"
        assert t_portal["status"] == "BLOCKED"

        # 2. Cannot complete Step 2 while prerequisite Step 1 is incomplete -> 400
        r_bad = client.patch(
            f"/api/v1/plans/tasks/{t_portal['task_id']}",
            headers={"Authorization": f"Bearer {tok}"},
            json={"session_id": sid, "status": "COMPLETED"},
        )
        assert r_bad.status_code == 400

        # 3. Complete Step 1 -> unblocks Step 2 to PENDING
        r_ok1 = client.patch(
            f"/api/v1/plans/tasks/{t_prereq['task_id']}",
            headers={"Authorization": f"Bearer {tok}"},
            json={"session_id": sid, "status": "COMPLETED"},
        )
        assert r_ok1.status_code == 200
        assert r_ok1.json()["tasks"][1]["status"] == "PENDING"

        # 4. Record citizen-reported follow-up with masked reference number
        r_fu = client.post(
            "/api/v1/plans/follow-up",
            headers={"Authorization": f"Bearer {tok}"},
            json={"session_id": sid, "status": "SUBMISSION_REPORTED", "reference_number": "MH2026987654"},
        )
        assert r_fu.status_code == 200
        evt = r_fu.json()["status_events"][0]
        assert evt["provenance"] == "citizen_self_reported"
        assert evt["masked_reference_number"] == "********7654"

        # 5. Helper share summary excludes PII & session tokens
        r_sh = client.get(
            f"/api/v1/plans/share?session_id={sid}",
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert r_sh.status_code == 200
        assert r_sh.json()["official_portal_urls"] == ["https://aaplesarkar.mahaonline.gov.in/"]
        assert sid not in str(r_sh.json())
    finally:
        app.dependency_overrides.clear()
