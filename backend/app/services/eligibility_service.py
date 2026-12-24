"""Session-scoped eligibility evaluation, fact confirmation, and invalidation service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.rules import QuestionField, RuleNode
from app.schemas.session import (
    CitizenSession,
    ConfirmedFact,
    EligibilityEvaluation,
    TriStateVerdict,
)
from app.services.eligibility_engine import (
    SchemeEligibilityResult,
    evaluate_scheme_rules,
)
from app.services.questionnaire_service import (
    AdaptiveQuestion,
    select_adaptive_questions,
)


class FactConfirmRequest(BaseModel):
    session_id: Optional[str] = None
    fact_key: str = Field(..., min_length=2, max_length=100)
    value: Any
    value_type: Literal["string", "number", "boolean", "date", "list"] = "string"
    provenance: Literal[
        "user_text", "user_mcq", "user_voice_confirmed", "ocr_confirmed"
    ] = "user_text"
    explicit_confirmation: bool = True


class FactSkipRequest(BaseModel):
    session_id: Optional[str] = None
    fact_key: str = Field(..., min_length=2, max_length=100)


class EvaluateRequest(BaseModel):
    session_id: Optional[str] = None
    scheme_ids: Optional[List[str]] = None


class EligibilitySummaryResponse(BaseModel):
    session_id: str
    eligible: List[SchemeEligibilityResult] = Field(default_factory=list)
    needs_info: List[SchemeEligibilityResult] = Field(default_factory=list)
    unmet: List[SchemeEligibilityResult] = Field(default_factory=list)
    discovery_only: List[SchemeEligibilityResult] = Field(default_factory=list)
    next_questions: List[AdaptiveQuestion] = Field(default_factory=list)
    confirmed_facts: List[ConfirmedFact] = Field(default_factory=list)
    skipped_fact_keys: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Preliminary screening only. Official eligibility and approval rest solely with the government authority."
    )


def _extract_title_map(row: Dict[str, Any]) -> Dict[str, str]:
    title = row.get("title")
    if isinstance(title, dict):
        tr = title.get("translations")
        if isinstance(tr, dict):
            return {str(k): str(v) for k, v in tr.items()}
        return {str(k): str(v) for k, v in title.items() if isinstance(v, str)}
    return {"en-IN": str(row.get("canonical_slug") or row.get("scheme_id") or "")}


class EligibilityService:
    """Orchestrates deterministic evaluation, fact persistence, and obsolete-eval invalidation."""

    def __init__(
        self,
        repo: FirestoreRepository,
        *,
        allow_synthetic_in_tests: bool = False,
    ) -> None:
        self._repo = repo
        self._allow_synthetic = allow_synthetic_in_tests

    def _load_confirmed_facts(
        self, session_id: str, ctx: AccessContext
    ) -> Dict[str, ConfirmedFact]:
        rows = self._repo.query_docs(
            "facts",
            ctx,
            filters=[("session_id", "==", session_id)],
            limit=200,
        )
        facts: Dict[str, ConfirmedFact] = {}
        for row in rows:
            fact = ConfirmedFact(**row)
            if fact.explicit_confirmation:
                facts[fact.fact_key] = fact
        return facts

    def _invalidate_evaluations(self, session_id: str, ctx: AccessContext) -> None:
        rows = self._repo.query_docs(
            "evaluations",
            ctx,
            filters=[("session_id", "==", session_id)],
            limit=200,
        )
        for row in rows:
            if not row.get("is_outdated"):
                doc_id = str(row.get("evaluation_id") or row.get("id") or "")
                if doc_id:
                    updated = dict(row)
                    updated["is_outdated"] = True
                    self._repo.set_doc("evaluations", doc_id, updated, ctx)

    def confirm_fact(
        self, session: CitizenSession, req: FactConfirmRequest
    ) -> EligibilitySummaryResponse:
        if not req.explicit_confirmation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only explicitly confirmed citizen facts may be used for eligibility evaluation.",
            )

        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        now = datetime.now(timezone.utc)
        fact_id = f"{session.session_id}__{req.fact_key}"
        fact = ConfirmedFact(
            fact_id=fact_id,
            session_id=session.session_id,
            fact_key=req.fact_key,
            value=req.value,
            value_type=req.value_type,
            provenance=req.provenance,
            explicit_confirmation=True,
            confirmed_at=now,
        )
        self._repo.set_doc(
            "facts",
            fact_id,
            fact.model_dump(mode="json"),
            ctx,
        )

        # Remove from skipped_fact_keys if previously skipped
        if req.fact_key in session.skipped_fact_keys:
            session_row = self._repo.get_doc("sessions", session.session_id, ctx)
            if session_row is not None:
                session_row["skipped_fact_keys"] = [
                    k for k in session.skipped_fact_keys if k != req.fact_key
                ]
                session_row["updated_at"] = now
                self._repo.set_doc("sessions", session.session_id, session_row, ctx)
                session.skipped_fact_keys = session_row["skipped_fact_keys"]

        self._invalidate_evaluations(session.session_id, ctx)
        return self.evaluate(session)

    def skip_fact(
        self, session: CitizenSession, fact_key: str
    ) -> EligibilitySummaryResponse:
        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        now = datetime.now(timezone.utc)

        # Delete any prior confirmed fact for this key so edited-to-unknown is clean
        fact_id = f"{session.session_id}__{fact_key}"
        existing = self._repo.get_doc("facts", fact_id, ctx)
        if existing is not None:
            self._repo.delete_doc("facts", fact_id, ctx)

        if fact_key not in session.skipped_fact_keys:
            session_row = self._repo.get_doc("sessions", session.session_id, ctx)
            if session_row is not None:
                skipped = list(session_row.get("skipped_fact_keys") or [])
                if fact_key not in skipped:
                    skipped.append(fact_key)
                session_row["skipped_fact_keys"] = skipped
                session_row["updated_at"] = now
                self._repo.set_doc("sessions", session.session_id, session_row, ctx)
                session.skipped_fact_keys = skipped

        self._invalidate_evaluations(session.session_id, ctx)
        return self.evaluate(session)

    def _load_published_schemes(
        self, scheme_ids: Optional[List[str]], ctx: AccessContext
    ) -> List[Dict[str, Any]]:
        if scheme_ids:
            rows = []
            for sid in scheme_ids:
                row = self._repo.get_doc("schemes", sid, ctx)
                if row is not None and is_publicly_visible(
                    row, allow_synthetic=self._allow_synthetic
                ):
                    rows.append(to_public_view(row))
            return rows

        rows = self._repo.query_docs("schemes", ctx, limit=50)
        return [
            to_public_view(row)
            for row in rows
            if is_publicly_visible(row, allow_synthetic=self._allow_synthetic)
        ]

    def evaluate(
        self,
        session: CitizenSession,
        scheme_ids: Optional[List[str]] = None,
    ) -> EligibilitySummaryResponse:
        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        sys_ctx = AccessContext(actor_role="system", user_id="eligibility_service")

        target_ids = scheme_ids or session.candidate_scheme_ids or None
        schemes = self._load_published_schemes(target_ids, cat_ctx)
        confirmed = self._load_confirmed_facts(session.session_id, citizen_ctx)

        results: List[SchemeEligibilityResult] = []
        question_catalog: Dict[str, QuestionField] = {}
        now = datetime.now(timezone.utc)

        for scheme in schemes:
            sid = str(scheme.get("scheme_id") or scheme.get("id") or "")
            ver_id = str(scheme.get("active_version_id") or "")
            version_doc = (
                self._repo.get_doc("scheme_versions", ver_id, sys_ctx) if ver_id else None
            )

            rule_node: Optional[RuleNode] = None
            if version_doc:
                snapshot = version_doc.get("snapshot") if isinstance(version_doc.get("snapshot"), dict) else {}
                raw_rules = version_doc.get("eligibility_rules") or snapshot.get("eligibility_rules")
                rule_group_id = version_doc.get("rule_group_id") or snapshot.get("rule_group_id") or scheme.get("rule_group_id")
                if isinstance(raw_rules, dict):
                    rule_node = RuleNode(**raw_rules)
                elif rule_group_id:
                    r_doc = self._repo.get_doc(
                        "eligibility_rules", str(rule_group_id), sys_ctx
                    )
                    if isinstance(r_doc, dict):
                        rule_node = RuleNode(**r_doc)
                for q_raw in (version_doc.get("question_fields") or snapshot.get("question_fields") or []):
                    if isinstance(q_raw, dict):
                        qf = QuestionField(**q_raw)
                        question_catalog.setdefault(qf.fact_key, qf)

            res = evaluate_scheme_rules(
                scheme_id=sid,
                scheme_version_id=ver_id or "unversioned",
                title=_extract_title_map(scheme),
                lifecycle_status=str(scheme.get("lifecycle_status", "REVIEWED_DISCOVERY")),
                rules=rule_node,
                confirmed_facts=confirmed,
            )
            results.append(res)

            # Persist fresh evaluation record
            eval_id = f"{session.session_id}__{sid}"
            eval_record = EligibilityEvaluation(
                evaluation_id=eval_id,
                session_id=session.session_id,
                scheme_id=sid,
                scheme_version_id=res.scheme_version_id,
                verdict=res.verdict,
                satisfied_rule_ids=[r.rule_id for r in res.satisfied_rules],
                unmet_rule_ids=[r.rule_id for r in res.unmet_rules],
                unknown_rule_ids=[r.rule_id for r in res.unknown_rules],
                is_outdated=False,
                evaluated_at=now,
            )
            self._repo.set_doc(
                "evaluations",
                eval_id,
                eval_record.model_dump(mode="json"),
                citizen_ctx,
            )

        questions = select_adaptive_questions(
            evaluations=results,
            question_catalog=question_catalog,
            confirmed_facts=confirmed,
            skipped_fact_keys=set(session.skipped_fact_keys),
        )

        return EligibilitySummaryResponse(
            session_id=session.session_id,
            eligible=[r for r in results if not r.is_discovery_only and r.verdict == TriStateVerdict.PASS],
            needs_info=[r for r in results if not r.is_discovery_only and r.verdict == TriStateVerdict.UNKNOWN],
            unmet=[r for r in results if not r.is_discovery_only and r.verdict == TriStateVerdict.FAIL],
            discovery_only=[r for r in results if r.is_discovery_only],
            next_questions=questions,
            confirmed_facts=list(confirmed.values()),
            skipped_fact_keys=list(session.skipped_fact_keys),
        )
