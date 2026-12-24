"""Tests for 12-operator K3 eligibility engine, adaptive questionnaire, and APIs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from app.api.v1 import eligibility as elig_api
from app.main import app
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.rules import RuleNode, RuleOperator
from app.schemas.session import ConfirmedFact, TriStateVerdict
from app.services.eligibility_engine import evaluate_rule_node
from app.services.eligibility_service import EligibilityService


def _fact(key: str, value: Any, *, confirmed: bool = True) -> ConfirmedFact:
    return ConfirmedFact(
        fact_id=f"f_{key}",
        session_id="sess_test_1",
        fact_key=key,
        value=value,
        value_type="number" if isinstance(value, (int, float)) else "string",
        provenance="user_text",
        explicit_confirmation=confirmed,
        confirmed_at=datetime.now(timezone.utc),
    )


def test_all_12_rule_operators_k3_boundaries_and_invalid_values() -> None:
    ast = RuleNode(
        rule_id="root_and",
        operator=RuleOperator.AND,
        children=[
            RuleNode(rule_id="r_eq", operator=RuleOperator.EQ, fact_key="state", value="MH"),
            RuleNode(rule_id="r_neq", operator=RuleOperator.NEQ, fact_key="gov_emp", value="yes"),
            RuleNode(rule_id="r_in", operator=RuleOperator.IN, fact_key="category", values=["SC", "ST", "GEN"]),
            RuleNode(rule_id="r_notin", operator=RuleOperator.NOT_IN, fact_key="tax_status", values=["high"]),
            RuleNode(rule_id="r_lt", operator=RuleOperator.LT, fact_key="income", value=250000),
            RuleNode(rule_id="r_lte", operator=RuleOperator.LTE, fact_key="land_acres", value=5.0),
            RuleNode(rule_id="r_gt", operator=RuleOperator.GT, fact_key="marks", value=60),
            RuleNode(rule_id="r_gte", operator=RuleOperator.GTE, fact_key="attendance", value=75),
            RuleNode(rule_id="r_btw", operator=RuleOperator.BETWEEN, fact_key="age", min_value=21, max_value=65),
            RuleNode(
                rule_id="r_or",
                operator=RuleOperator.OR,
                children=[
                    RuleNode(rule_id="r_widow", operator=RuleOperator.EQ, fact_key="is_widow", value=True),
                    RuleNode(rule_id="r_bpl", operator=RuleOperator.EQ, fact_key="bpl_card", value=True),
                ],
            ),
            RuleNode(
                rule_id="r_not",
                operator=RuleOperator.NOT,
                children=[
                    RuleNode(rule_id="r_excl", operator=RuleOperator.EQ, fact_key="has_car", value=True)
                ],
            ),
        ],
    )

    # 1. Exact boundary PASS across all 12 operators
    facts_pass = {
        "state": _fact("state", "MH"),
        "gov_emp": _fact("gov_emp", "no"),
        "category": _fact("category", "GEN"),
        "tax_status": _fact("tax_status", "exempt"),
        "income": _fact("income", 249999),
        "land_acres": _fact("land_acres", 5.0),  # LTE boundary
        "marks": _fact("marks", 61),
        "attendance": _fact("attendance", 75),  # GTE boundary
        "age": _fact("age", 21),  # BETWEEN lower boundary
        "is_widow": _fact("is_widow", True),
        # bpl_card intentionally missing -> OR still PASSes!
        "has_car": _fact("has_car", False),
    }
    verdict, traces = evaluate_rule_node(ast, facts_pass)
    assert verdict == TriStateVerdict.PASS
    assert len(traces) == 12

    # 2. Unconfirmed fact treated as UNKNOWN (never trusted)
    facts_unconfirmed = dict(facts_pass)
    facts_unconfirmed["age"] = _fact("age", 21, confirmed=False)
    v_unconf, _ = evaluate_rule_node(ast, facts_unconfirmed)
    assert v_unconf == TriStateVerdict.UNKNOWN

    # 3. Invalid non-numeric string for numeric rule -> UNKNOWN safely (never crashes)
    facts_bad = dict(facts_pass)
    facts_bad["income"] = _fact("income", "not-a-number")
    v_bad, _ = evaluate_rule_node(ast, facts_bad)
    assert v_bad == TriStateVerdict.UNKNOWN

    # 4. Boundary FAIL on LT (250000 < 250000 is False) -> AND short-circuits FAIL even if age missing
    facts_fail = dict(facts_pass)
    facts_fail["income"] = _fact("income", 250000)
    del facts_fail["age"]
    v_fail, _ = evaluate_rule_node(ast, facts_fail)
    assert v_fail == TriStateVerdict.FAIL


def test_eligibility_apis_adaptive_questionnaire_invalidation_and_skip() -> None:
    client = TestClient(app)
    assert client.get("/api/v1/eligibility/questionnaire").status_code == 401

    r_sess = client.post("/api/v1/sessions", json={"locale": "en-IN", "consent_accepted": True})
    assert r_sess.status_code == 201
    session_id = r_sess.json()["session"]["session_id"]
    token = r_sess.json()["guest_token"]
    client.patch(
        f"/api/v1/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"candidate_scheme_ids": ["sch_syn_elig_1", "sch_syn_elig_2"]},
    )

    repo = FirestoreRepository()
    db = repo._client()
    future = datetime.now(timezone.utc) + timedelta(days=30)

    # Seed two WORKFLOW_READY schemes sharing state_of_residence + one discovery-only scheme
    db.collection("schemes").document("sch_syn_elig_1").set(
        {
            "scheme_id": "sch_syn_elig_1",
            "canonical_slug": "syn-pension-1",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Synthetic Pension One"}},
            "lifecycle_status": "WORKFLOW_READY",
            "active_version_id": "sver_elig_1",
            "decision_id": "d1",
            "review_hash": "h1",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("sver_elig_1").set(
        {
            "scheme_version_id": "sver_elig_1",
            "scheme_id": "sch_syn_elig_1",
            "eligibility_rules": {
                "rule_id": "r_p1",
                "operator": "AND",
                "children": [
                    {
                        "rule_id": "r_p1_state",
                        "operator": "EQ",
                        "fact_key": "state_of_residence",
                        "value": "MH",
                        "evidence_source_version_id": "sv_1",
                    },
                    {
                        "rule_id": "r_p1_age",
                        "operator": "GTE",
                        "fact_key": "age",
                        "value": 65,
                        "evidence_source_version_id": "sv_1",
                    },
                ],
            },
            "question_fields": [
                {
                    "fact_key": "state_of_residence",
                    "input_type": "multiple_choice",
                    "prompt": {"translations": {"en-IN": "Which state do you reside in?"}},
                    "options": [
                        {"value": "MH", "label": {"translations": {"en-IN": "Maharashtra"}}},
                        {"value": "OTHER", "label": {"translations": {"en-IN": "Other State"}}},
                    ],
                },
                {
                    "fact_key": "age",
                    "input_type": "numeric",
                    "prompt": {"translations": {"en-IN": "What is your age?"}},
                },
            ],
        }
    )
    db.collection("schemes").document("sch_syn_elig_2").set(
        {
            "scheme_id": "sch_syn_elig_2",
            "canonical_slug": "syn-discovery-only",
            "sector": "social_welfare",
            "title": {"translations": {"en-IN": "Discovery Only Scheme"}},
            "lifecycle_status": "REVIEWED_DISCOVERY",
            "active_version_id": "sver_disc_2",
            "decision_id": "d2",
            "review_hash": "h2",
            "visible_until": future,
            "verified_fields": ["title"],
            "is_synthetic": True,
        }
    )
    db.collection("scheme_versions").document("sver_disc_2").set(
        {"scheme_version_id": "sver_disc_2", "scheme_id": "sch_syn_elig_2"}
    )

    class _TestRepo(FirestoreRepository):
        def query_docs(self, collection: str, ctx: Any, filters: Any = None, limit: int = 50) -> list[dict[str, Any]]:
            if collection in ("schemes", "scheme_versions"):
                return [{**s.to_dict(), "id": s.id} for s in db.collection(collection).limit(limit).stream()]
            return super().query_docs(collection, ctx, filters=filters, limit=limit)

        def get_doc(self, collection: str, doc_id: str, ctx: Any) -> dict[str, Any] | None:
            if collection in ("schemes", "scheme_versions"):
                snap = db.collection(collection).document(doc_id).get()
                return {**snap.to_dict(), "id": snap.id} if snap.exists else None
            return super().get_doc(collection, doc_id, ctx)

    app.dependency_overrides[elig_api._get_eligibility_service] = lambda: EligibilityService(
        _TestRepo(), allow_synthetic_in_tests=True
    )
    try:
        # 1. Initial questionnaire: 1 needs_info, 1 discovery_only, 2 unresolved questions
        r1 = client.get(
            f"/api/v1/eligibility/questionnaire?session_id={session_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r1.status_code == 200
        b1 = r1.json()
        assert len(b1["needs_info"]) == 1
        assert len(b1["discovery_only"]) == 1
        assert {q["fact_key"] for q in b1["next_questions"]} == {"state_of_residence", "age"}

        # 2. Unconfirmed fact rejected -> 400
        r_unconf = client.post(
            "/api/v1/eligibility/facts",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "session_id": session_id,
                "fact_key": "state_of_residence",
                "value": "MH",
                "explicit_confirmation": False,
            },
        )
        assert r_unconf.status_code == 400

        # 3. Confirm state=MH & age=67 -> PASS!
        client.post(
            "/api/v1/eligibility/facts",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "fact_key": "state_of_residence", "value": "MH", "provenance": "user_mcq"},
        )
        r_pass = client.post(
            "/api/v1/eligibility/facts",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "fact_key": "age", "value": 67, "value_type": "number"},
        )
        assert r_pass.status_code == 200
        assert len(r_pass.json()["eligible"]) == 1
        assert r_pass.json()["next_questions"] == []

        # 4. Edit age to 60 -> recomputes to FAIL!
        r_edit = client.post(
            "/api/v1/eligibility/facts",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "fact_key": "age", "value": 60, "value_type": "number"},
        )
        assert r_edit.status_code == 200
        assert len(r_edit.json()["unmet"]) == 1

        # 5. Skip age ("I don't know") -> removes confirmed age, recomputes to UNKNOWN, hides skipped question
        r_skip = client.post(
            "/api/v1/eligibility/skip",
            headers={"Authorization": f"Bearer {token}"},
            json={"session_id": session_id, "fact_key": "age"},
        )
        assert r_skip.status_code == 200
        assert len(r_skip.json()["needs_info"]) == 1
        assert "age" in r_skip.json()["skipped_fact_keys"]
        assert r_skip.json()["next_questions"] == []
    finally:
        app.dependency_overrides.clear()
