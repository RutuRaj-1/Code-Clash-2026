"""Tests for conditional ALL/ANY document readiness, prerequisite DAG cycles, and isolation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from app.api.v1 import documents as docs_api
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.services.document_readiness_service import DocumentReadinessService


def test_document_readiness_all_any_cycles_and_cross_session_isolation() -> None:
    client = TestClient(app)
    assert client.get("/api/v1/documents/checklist").status_code == 401

    r_s1 = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    r_s2 = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    s1_id, s1_tok = r_s1.json()["session"]["session_id"], r_s1.json()["guest_token"]
    s2_id, s2_tok = r_s2.json()["session"]["session_id"], r_s2.json()["guest_token"]

    repo = FirestoreRepository()
    db = repo._client()
    future = datetime.now(timezone.utc) + timedelta(days=30)

    # Seed document types, ALL/ANY groups, services (including 1 unavailable + 1 cycle), scheme
    db.collection("document_types").document("doc_income").set(
        {
            "doc_type_id": "doc_income",
            "name": {"translations": {"en-IN": "Income Certificate"}},
            "category": "income",
            "issuing_service_id": "svc_income",
        }
    )
    db.collection("document_types").document("doc_ration").set(
        {
            "doc_type_id": "doc_ration",
            "name": {"translations": {"en-IN": "Ration Card"}},
            "category": "residence",
        }
    )
    db.collection("document_types").document("doc_domicile").set(
        {
            "doc_type_id": "doc_domicile",
            "name": {"translations": {"en-IN": "Domicile Certificate"}},
            "category": "residence",
        }
    )
    db.collection("document_types").document("doc_disability").set(
        {
            "doc_type_id": "doc_disability",
            "name": {"translations": {"en-IN": "UDID Disability Card"}},
            "category": "medical",
        }
    )

    db.collection("document_groups").document("grp_all").set(
        {
            "group_id": "grp_all",
            "logic": "ALL",
            "title": {"translations": {"en-IN": "Mandatory Income Proof"}},
            "members": [{"doc_type_id": "doc_income", "is_mandatory": True}],
        }
    )
    db.collection("document_groups").document("grp_any").set(
        {
            "group_id": "grp_any",
            "logic": "ANY",
            "title": {"translations": {"en-IN": "Residence Proof (Any One)"}},
            "members": [
                {"doc_type_id": "doc_ration", "is_mandatory": True},
                {"doc_type_id": "doc_domicile", "is_mandatory": True},
            ],
        }
    )
    db.collection("document_groups").document("grp_cond").set(
        {
            "group_id": "grp_cond",
            "logic": "ALL",
            "title": {"translations": {"en-IN": "Disability Proof (Conditional)"}},
            "condition_rule": {
                "rule_id": "r_divyang",
                "operator": "EQ",
                "fact_key": "has_disability",
                "value": True,
            },
            "members": [{"doc_type_id": "doc_disability", "is_mandatory": True}],
        }
    )

    # Services: svc_income depends on svc_prereq_draft (unavailable) AND forms a cycle with svc_cycle
    db.collection("services").document("svc_income").set(
        {
            "service_id": "svc_income",
            "canonical_slug": "income-cert-svc",
            "service_category": "issuance",
            "title": {"translations": {"en-IN": "Income Certificate Issuance"}},
            "official_channels": ["official_portal"],
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sv_inc",
            "decision_id": "d1",
            "review_hash": "h1",
            "visible_until": future,
            "verified_fields": ["title", "official_channels"],
            "is_synthetic": True,
        }
    )
    db.collection("services").document("svc_cycle").set(
        {
            "service_id": "svc_cycle",
            "canonical_slug": "cycle-svc",
            "service_category": "verification",
            "title": {"translations": {"en-IN": "Address Verification"}},
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sv_cyc",
            "decision_id": "d2",
            "review_hash": "h2",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("prerequisite_edges").document("e_cyc_1").set(
        {
            "edge_id": "e_cyc_1",
            "source_entity_type": "service",
            "source_entity_id": "svc_income",
            "target_service_id": "svc_cycle",
            "edge_type": "PREREQUISITE_OF",
            "priority": 1,
        }
    )
    db.collection("prerequisite_edges").document("e_cyc_2").set(
        {
            "edge_id": "e_cyc_2",
            "source_entity_type": "service",
            "source_entity_id": "svc_cycle",
            "target_service_id": "svc_income",
            "edge_type": "PREREQUISITE_OF",
            "priority": 1,
        }
    )
    db.collection("prerequisite_edges").document("e_unavail").set(
        {
            "edge_id": "e_unavail",
            "source_entity_type": "service",
            "source_entity_id": "svc_income",
            "target_service_id": "svc_unpublished_draft",
            "edge_type": "PREREQUISITE_OF",
            "priority": 2,
        }
    )

    db.collection("schemes").document("sch_doc_1").set(
        {
            "scheme_id": "sch_doc_1",
            "canonical_slug": "doc-test-scheme",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Doc Test Scheme"}},
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "ver_doc_1",
            "decision_id": "d3",
            "review_hash": "h3",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("ver_doc_1").set(
        {
            "scheme_version_id": "ver_doc_1",
            "scheme_id": "sch_doc_1",
            "required_doc_group_ids": ["grp_all", "grp_any", "grp_cond"],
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

    app.dependency_overrides[docs_api._get_readiness_service] = lambda: DocumentReadinessService(
        _TestRepo(), allow_synthetic_in_tests=True
    )
    try:
        # 1. Checklist evaluates ALL/ANY/CONDITIONAL + detects cycle + reports unavailable prereq
        r1 = client.get(
            f"/api/v1/documents/checklist?session_id={s1_id}&target_type=scheme&target_id=sch_doc_1",
            headers={"Authorization": f"Bearer {s1_tok}"},
        )
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1["summary_counts"]["MISSING"] == 3
        assert b1["summary_counts"]["CONDITIONAL"] == 1
        assert b1["cycle_detected"] is True
        timeline = b1["resolution_timeline"]
        # Prerequisite svc_cycle appears BEFORE svc_income in topological order!
        svc_order = [s["service_id"] for s in timeline]
        assert svc_order.index("svc_cycle") < svc_order.index("svc_income")
        unavail = [s for s in timeline if s["service_id"] == "svc_unpublished_draft"][0]
        assert unavail["service_available"] is False

        # 2. Confirm doc_ration AVAILABLE -> satisfies ANY group!
        r_pos = client.post(
            "/api/v1/documents/possession",
            headers={"Authorization": f"Bearer {s1_tok}"},
            json={
                "session_id": s1_id,
                "doc_type_id": "doc_ration",
                "possession_status": "AVAILABLE",
                "target_type": "scheme",
                "target_id": "sch_doc_1",
            },
        )
        assert r_pos.status_code == 200
        any_grp = [g for g in r_pos.json()["groups"] if g["group_id"] == "grp_any"][0]
        assert any_grp["group_satisfied"] is True

        # 3. Cross-session isolation: Session 2 cannot mutate or read Session 1's possession
        r_cross = client.get(
            f"/api/v1/documents/checklist?session_id={s1_id}&target_type=scheme&target_id=sch_doc_1",
            headers={"Authorization": f"Bearer {s2_tok}"},
        )
        assert r_cross.status_code in (401, 403)

        r_s2_own = client.get(
            f"/api/v1/documents/checklist?session_id={s2_id}&target_type=scheme&target_id=sch_doc_1",
            headers={"Authorization": f"Bearer {s2_tok}"},
        )
        any_grp_s2 = [g for g in r_s2_own.json()["groups"] if g["group_id"] == "grp_any"][0]
        assert any_grp_s2["group_satisfied"] is False

        # 4. ANY group satisfied by doc_ration MUST NOT count unchosen alternative as MISSING
        any_grp_s1 = [g for g in r_pos.json()["groups"] if g["group_id"] == "grp_any"][0]
        assert any_grp_s1["group_satisfied"] is True
        assert r_pos.json()["summary_counts"]["NOT_APPLICABLE"] >= 1
    finally:
        app.dependency_overrides.clear()


def test_corrects_edge_only_triggers_when_correction_needed() -> None:
    """A CORRECTS edge (e.g. Aadhaar update) must not trigger solely because doc_aadhaar is MISSING."""
    from app.repositories.boundary import AccessContext
    from app.services.document_readiness_service import DocumentReadinessService

    class _FakeRepo:
        def query_docs(self, collection: str, ctx: Any, filters: Any = None, limit: int = 50) -> list[dict[str, Any]]:
            if collection == "prerequisite_edges":
                return [
                    {
                        "edge_id": "edge_aadhaar_fix",
                        "source_entity_type": "document",
                        "source_entity_id": "doc_aadhaar",
                        "target_service_id": "svc_uidai_aadhaar_update",
                        "required_doc_type_id": "doc_aadhaar",
                        "edge_type": "CORRECTS",
                        "priority": 1,
                    }
                ]
            return []

        def get_doc(self, collection: str, doc_id: str, ctx: Any) -> dict[str, Any] | None:
            if collection == "services" and doc_id == "svc_uidai_aadhaar_update":
                return {
                    "service_id": "svc_uidai_aadhaar_update",
                    "name": {"translations": {"en-IN": "Aadhaar Update"}},
                    "lifecycle_status": "REVIEWED_DISCOVERY",
                    "is_synthetic": False,
                    "active_version_id": "v1",
                    "decision_id": "d1",
                    "review_hash": "h1",
                    "visible_until": datetime.now(timezone.utc) + timedelta(days=30),
                    "verified_fields": ["name"],
                }
            return None

    svc = DocumentReadinessService(_FakeRepo(), allow_synthetic_in_tests=True)  # type: ignore[arg-type]
    ctx = AccessContext(actor_role="citizen", session_id="public_discovery")

    # Missing doc_aadhaar without NEEDS_VERIFICATION -> no CORRECTS service
    tl_missing, _, _ = svc._resolve_dependencies(["doc_aadhaar"], ctx, {}, docs_needing_correction=set())
    assert tl_missing == []

    # doc_aadhaar in docs_needing_correction -> CORRECTS service included
    tl_fix, _, _ = svc._resolve_dependencies(["doc_aadhaar"], ctx, {}, docs_needing_correction={"doc_aadhaar"})
    assert [s.service_id for s in tl_fix] == ["svc_uidai_aadhaar_update"]
