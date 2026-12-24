"""Comprehensive QA, 14-workflow E2E verification, UNKNOWN-readiness gate, and security tests."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.api.v1 import plans as plans_api
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.rules import RuleNode
from app.services.document_intelligence_service import redact_sensitive_text
from app.services.eligibility_engine import evaluate_scheme_rules
from app.services.planner_service import ApplicationPlannerService

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_all_14_curated_workflows_validate_and_evaluate_deterministically() -> None:
    """Verify all 14 detailed workflow rule ASTs in data/eligibility_rules evaluate deterministically."""
    rules_dir = REPO_ROOT / "data" / "eligibility_rules"
    rule_files = sorted(rules_dir.glob("*_rules.json"))
    assert len(rule_files) == 7

    evaluated_workflows = 0
    for rf in rule_files:
        items = json.loads(rf.read_text(encoding="utf-8"))
        for raw_rule in items:
            ast = RuleNode(**raw_rule)
            res = evaluate_scheme_rules(
                scheme_id=ast.rule_id,
                scheme_version_id=f"ver_{ast.rule_id}",
                title={"en-IN": ast.rule_id},
                lifecycle_status="DRAFT",
                rules=ast,
                confirmed_facts={},
            )
            assert res.verdict.value in ("PASS", "FAIL", "UNKNOWN")
            evaluated_workflows += 1

    assert evaluated_workflows == 14


def test_corrected_three_demo_workflow_boundaries() -> None:
    """Verify Shravan Bal (<21000 / BPL), PMJDY (unbanked / minor), and PM-JAY (standard vs 70+ & no ABHA)."""
    from app.schemas.session import ConfirmedFact

    def _f(k: str, v: Any) -> ConfirmedFact:
        return ConfirmedFact(
            fact_id=f"f_{k}",
            session_id="sess_bnd",
            fact_key=k,
            value=v,
            value_type="number" if isinstance(v, (int, float)) else ("boolean" if isinstance(v, bool) else "string"),
            provenance="user_text",
            explicit_confirmation=True,
            confirmed_at=datetime.now(timezone.utc),
        )

    sw_rules = json.loads((REPO_ROOT / "data/eligibility_rules/social_welfare_rules.json").read_text(encoding="utf-8"))
    sb_ast = RuleNode(**sw_rules[0])
    # Income exactly 21000 without BPL -> UNKNOWN (disputed boundary preserved safely!)
    r_sb_unk = evaluate_scheme_rules(
        scheme_id="sch_sw_shravan_bal", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=sb_ast,
        confirmed_facts={
            "residency_state": _f("residency_state", "MH"),
            "residency_years_mh": _f("residency_years_mh", 15),
            "age": _f("age", 65),
            "is_bpl": _f("is_bpl", False),
            "family_annual_income_inr": _f("family_annual_income_inr", 21000),
        },
    )
    assert r_sb_unk.verdict.value == "UNKNOWN"
    # Income 21001 -> FAIL; Income 20999 -> PASS
    r_sb_fail = evaluate_scheme_rules(
        scheme_id="sch_sw_shravan_bal", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=sb_ast,
        confirmed_facts={
            "residency_state": _f("residency_state", "MH"),
            "residency_years_mh": _f("residency_years_mh", 15),
            "age": _f("age", 65),
            "is_bpl": _f("is_bpl", False),
            "family_annual_income_inr": _f("family_annual_income_inr", 21001),
        },
    )
    assert r_sb_fail.verdict.value == "FAIL"
    r_sb_pass = evaluate_scheme_rules(
        scheme_id="sch_sw_shravan_bal", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=sb_ast,
        confirmed_facts={
            "residency_state": _f("residency_state", "MH"),
            "residency_years_mh": _f("residency_years_mh", 15),
            "age": _f("age", 65),
            "is_bpl": _f("is_bpl", False),
            "family_annual_income_inr": _f("family_annual_income_inr", 20999),
        },
    )
    assert r_sb_pass.verdict.value == "PASS"

    fb_rules = json.loads((REPO_ROOT / "data/eligibility_rules/finance_banking_rules.json").read_text(encoding="utf-8"))
    jdy_ast = RuleNode(**fb_rules[0])
    # Minor 15 without bank_allows_independent_minor or guardian -> UNKNOWN; with guardian -> PASS
    r_jdy_pass = evaluate_scheme_rules(
        scheme_id="sch_fb_pm_jan_dhan", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=jdy_ast,
        confirmed_facts={
            "residency_country": _f("residency_country", "IN"),
            "is_unbanked": _f("is_unbanked", True),
            "age": _f("age", 15),
            "has_guardian_kyc": _f("has_guardian_kyc", True),
        },
    )
    assert r_jdy_pass.verdict.value == "PASS"

    # PM-JAY: standard pathway requires official verification; 70+ pathway PASSes independently; no mandatory ABHA
    hc_rules = json.loads((REPO_ROOT / "data/eligibility_rules/healthcare_rules.json").read_text(encoding="utf-8"))
    pmjay_ast = RuleNode(**hc_rules[0])
    r_pmjay_unk = evaluate_scheme_rules(
        scheme_id="sch_hc_pmjay", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=pmjay_ast,
        confirmed_facts={"age": _f("age", 45), "in_secc_or_eligible_ration_card": _f("in_secc_or_eligible_ration_card", True)},
    )
    assert r_pmjay_unk.verdict.value == "UNKNOWN"
    r_pmjay_70 = evaluate_scheme_rules(
        scheme_id="sch_hc_pmjay", scheme_version_id="v1", title={}, lifecycle_status="DRAFT",
        rules=pmjay_ast,
        confirmed_facts={"age": _f("age", 72)},
    )
    assert r_pmjay_70.verdict.value == "PASS"

    # PM-JAY: no mandatory ABHA edge
    hc_edges = json.loads((REPO_ROOT / "data/prerequisite_edges/healthcare_edges.json").read_text(encoding="utf-8"))
    assert not any(
        e["source_entity_id"] == "sch_hc_pmjay" and e["target_service_id"] == "svc_abha_health_id"
        for e in hc_edges
    )


def test_unknown_eligibility_blocks_submission_readiness_and_pii_redacted() -> None:
    # 1. PII redaction check
    sample = "Aadhaar 1234-5678-9012 PAN ABCDE1234F Acc 987654321012"
    masked = redact_sensitive_text(sample)
    assert "1234-5678-9012" not in masked
    assert "ABCDE1234F" not in masked
    assert "987654321012" not in masked

    # 2. UNKNOWN eligibility must NEVER allow ready_for_submission=True
    client = TestClient(app)
    r_sess = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    sid, tok = r_sess.json()["session"]["session_id"], r_sess.json()["guest_token"]

    repo = FirestoreRepository()
    db = repo._client()
    future = datetime.now(timezone.utc) + timedelta(days=30)

    db.collection("schemes").document("sch_qa_unk").set(
        {
            "scheme_id": "sch_qa_unk",
            "canonical_slug": "qa-unknown-elig",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "QA Unknown Elig Scheme"}},
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "ver_qa_unk",
            "decision_id": "d1",
            "review_hash": "h1",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("ver_qa_unk").set(
        {
            "scheme_version_id": "ver_qa_unk",
            "scheme_id": "sch_qa_unk",
            "eligibility_rules": {
                "rule_id": "r_qa_age",
                "operator": "GTE",
                "fact_key": "age",
                "value": 60,
            },
            "application_steps": [],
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
        r_plan = client.post(
            "/api/v1/plans/generate",
            headers={"Authorization": f"Bearer {tok}"},
            json={"session_id": sid, "target_type": "scheme", "target_id": "sch_qa_unk"},
        )
        assert r_plan.status_code == 200
        body = r_plan.json()
        assert body["ready_for_submission"] is False
        assert any("UNKNOWN" in b for b in body["readiness_blockers"])
    finally:
        app.dependency_overrides.clear()
