"""Deterministic version-locked application planner, readiness gate, and follow-up service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import (
    ApplicationPlan,
    CitizenSession,
    PlanStatus,
    PlanTaskStatus,
    StatusEvent,
    TriStateVerdict,
)
from app.services.document_readiness_service import DocumentReadinessService
from app.services.eligibility_service import EligibilityService

TaskDisplayStatus = Literal["PENDING", "IN_PROGRESS", "COMPLETED", "BLOCKED"]


class PlannerTaskView(BaseModel):
    task_id: str
    plan_id: str
    step_number: int
    task_kind: Literal["prerequisite_service", "document_prep", "application_step"]
    title: Dict[str, str] = Field(default_factory=dict)
    description: Dict[str, str] = Field(default_factory=dict)
    channel: Optional[str] = None
    portal_url: Optional[str] = None
    is_mandatory: bool = True
    prerequisite_task_ids: List[str] = Field(default_factory=list)
    status: TaskDisplayStatus = "PENDING"
    status_reason: str = ""


class PlanBundleResponse(BaseModel):
    plan: ApplicationPlan
    target_type: Literal["scheme", "service"]
    target_id: str
    target_title: Dict[str, str] = Field(default_factory=dict)
    is_discovery_only: bool = False
    tasks: List[PlannerTaskView] = Field(default_factory=list)
    ready_for_submission: bool = False
    readiness_blockers: List[str] = Field(default_factory=list)
    status_events: List[StatusEvent] = Field(default_factory=list)
    disclaimer: str = (
        "JANSETU AI prepares your action plan and tracks self-reported progress only. Official submission and approval occur solely on government portals."
    )


class HelperShareSummary(BaseModel):
    target_title: str
    scheme_version_id: str
    checklist_items: List[Dict[str, str]]
    official_portal_urls: List[str]
    disclaimer: str = (
        "Non-sensitive preparation checklist only. Personal answers, IDs, and session tokens are excluded."
    )


def _loc_map(val: Any) -> Dict[str, str]:
    if isinstance(val, dict):
        tr = val.get("translations")
        if isinstance(tr, dict):
            return {str(k): str(v) for k, v in tr.items()}
        return {str(k): str(v) for k, v in val.items() if isinstance(v, str)}
    if isinstance(val, str) and val.strip():
        return {"en-IN": val.strip()}
    return {}


def mask_reference_number(raw: Optional[str]) -> Optional[str]:
    if not raw or not raw.strip():
        return None
    cleaned = raw.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"


def _to_storage_status(st: TaskDisplayStatus) -> str:
    return "COMPLETED_BY_USER" if st == "COMPLETED" else st


def _from_storage_status(st: str) -> TaskDisplayStatus:
    if st in ("COMPLETED_BY_USER", "COMPLETED"):
        return "COMPLETED"
    if st in ("PENDING", "IN_PROGRESS", "BLOCKED"):
        return st  # type: ignore[return-value]
    return "PENDING"


class ApplicationPlannerService:
    """Builds and updates deterministic, version-locked application plans."""

    def __init__(
        self,
        repo: FirestoreRepository,
        *,
        allow_synthetic_in_tests: bool = False,
    ) -> None:
        self._repo = repo
        self._allow_synthetic = allow_synthetic_in_tests
        self._elig = EligibilityService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )
        self._docs = DocumentReadinessService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )

    def _compute_readiness(
        self,
        *,
        tasks: List[PlannerTaskView],
        missing_docs_count: int,
        elig_verdict: Optional[TriStateVerdict],
        is_discovery_only: bool,
    ) -> tuple[bool, List[str]]:
        blockers: List[str] = []
        if is_discovery_only:
            blockers.append(
                "This is a discovery-only record; verified application steps are not yet published."
            )
        if elig_verdict == TriStateVerdict.FAIL:
            blockers.append("Preliminary eligibility screening indicates unmet criteria.")
        elif elig_verdict == TriStateVerdict.UNKNOWN:
            blockers.append(
                "Preliminary eligibility screening has unresolved criteria (UNKNOWN). Complete eligibility screening before submission."
            )
        if missing_docs_count > 0:
            blockers.append(
                f"{missing_docs_count} mandatory or unverified document(s) remain unresolved."
            )
        incomplete_mandatory = [
            t for t in tasks if t.is_mandatory and t.status != "COMPLETED"
        ]
        if incomplete_mandatory:
            blockers.append(
                f"{len(incomplete_mandatory)} mandatory preparation or application step(s) are not yet completed."
            )
        return (len(blockers) == 0), blockers

    def generate_plan(
        self,
        session: CitizenSession,
        *,
        target_type: Literal["scheme", "service"] = "scheme",
        target_id: Optional[str] = None,
        regenerate: bool = False,
    ) -> PlanBundleResponse:
        resolved_id = target_id or session.selected_scheme_id
        if not resolved_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please select a scheme or specify a target_id before generating a plan.",
            )

        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        sys_ctx = AccessContext(actor_role="system", user_id="planner_service")

        collection = "schemes" if target_type == "scheme" else "services"
        ver_collection = "scheme_versions" if target_type == "scheme" else "service_versions"
        raw_target = self._repo.get_doc(collection, resolved_id, cat_ctx)
        if raw_target is None or not is_publicly_visible(
            raw_target, allow_synthetic=self._allow_synthetic
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Published {target_type} '{resolved_id}' not found.",
            )

        pub_target = to_public_view(raw_target)
        ver_id = str(pub_target.get("active_version_id") or "unversioned")
        ver_doc = self._repo.get_doc(ver_collection, ver_id, sys_ctx) or {}
        is_discovery_only = (
            target_type == "scheme"
            and str(pub_target.get("lifecycle_status")) != "WORKFLOW_READY"
        )

        # Eligibility & Document Readiness inputs
        elig_verdict: Optional[TriStateVerdict] = None
        if target_type == "scheme" and not is_discovery_only:
            ev = self._elig.evaluate(session, scheme_ids=[resolved_id])
            all_ev = [*ev.eligible, *ev.needs_info, *ev.unmet]
            if all_ev:
                elig_verdict = all_ev[0].verdict

        checklist = self._docs.evaluate_readiness(
            session, target_type=target_type, target_id=resolved_id
        )
        missing_count = sum(
            1
            for g in checklist.groups
            if not g.group_satisfied
            and any(
                m.status in ("MISSING", "NEEDS_VERIFICATION") and m.is_mandatory
                for m in g.members
            )
        )

        plan_id = f"{session.session_id}__{target_type}__{resolved_id}"
        existing_plan = self._repo.get_doc("plans", plan_id, citizen_ctx)
        revision = int(existing_plan.get("revision", 1)) + 1 if (existing_plan and regenerate) else 1

        now = datetime.now(timezone.utc)
        tasks: List[PlannerTaskView] = []
        step_num = 1
        prereq_task_ids: List[str] = []

        # 1. Ordered prerequisite service tasks
        for dep in checklist.resolution_timeline:
            tid = f"{plan_id}__svc_{dep.service_id}"
            st: TaskDisplayStatus = "PENDING" if dep.service_available else "BLOCKED"
            reason = (
                f"Resolves: {', '.join(dep.resolves_doc_type_ids)}"
                if dep.service_available
                else (dep.unavailable_reason or "Prerequisite service unavailable.")
            )
            tasks.append(
                PlannerTaskView(
                    task_id=tid,
                    plan_id=plan_id,
                    step_number=step_num,
                    task_kind="prerequisite_service",
                    title=dep.title or {"en-IN": dep.service_id},
                    description={"en-IN": reason},
                    channel=dep.official_channels[0] if dep.official_channels else None,
                    is_mandatory=True,
                    prerequisite_task_ids=list(prereq_task_ids),
                    status=st,
                    status_reason=reason,
                )
            )
            prereq_task_ids.append(tid)
            step_num += 1

        # 2. Application steps from version-locked scheme/service
        raw_steps = list(
            ver_doc.get("application_steps") or pub_target.get("application_steps") or []
        )
        for s_raw in raw_steps:
            sid = str(s_raw.get("step_id") or f"step_{step_num}")
            tid = f"{plan_id}__{sid}"
            blocked = bool(prereq_task_ids) or missing_count > 0 or elig_verdict == TriStateVerdict.FAIL
            st = "BLOCKED" if blocked else "PENDING"
            reason = (
                "Blocked until prerequisite services and mandatory documents are resolved."
                if blocked
                else "Ready to perform on the official channel."
            )
            tasks.append(
                PlannerTaskView(
                    task_id=tid,
                    plan_id=plan_id,
                    step_number=step_num,
                    task_kind="application_step",
                    title=_loc_map(s_raw.get("title")) or {"en-IN": f"Step {step_num}"},
                    description=_loc_map(s_raw.get("description")),
                    channel=str(s_raw.get("channel")) if s_raw.get("channel") else None,
                    portal_url=str(s_raw.get("portal_url")) if s_raw.get("portal_url") else None,
                    is_mandatory=True,
                    prerequisite_task_ids=list(prereq_task_ids),
                    status=st,
                    status_reason=reason,
                )
            )
            step_num += 1

        ready, blockers = self._compute_readiness(
            tasks=tasks,
            missing_docs_count=missing_count,
            elig_verdict=elig_verdict,
            is_discovery_only=is_discovery_only,
        )
        plan_status = (
            PlanStatus.BLOCKED
            if blockers
            else PlanStatus.READY_FOR_REVIEW
        )
        plan = ApplicationPlan(
            plan_id=plan_id,
            session_id=session.session_id,
            scheme_id=resolved_id,
            scheme_version_id=ver_id,
            revision=revision,
            status=plan_status,
            created_at=now,
            updated_at=now,
        )
        plan_payload = plan.model_dump(mode="json")
        plan_payload["target_type"] = target_type
        plan_payload["target_title"] = _loc_map(
            pub_target.get("title") or pub_target.get("name")
        )
        plan_payload["is_discovery_only"] = is_discovery_only
        self._repo.set_doc("plans", plan_id, plan_payload, citizen_ctx)

        for t in tasks:
            t_payload = t.model_dump(mode="json")
            t_payload["session_id"] = session.session_id
            t_payload["status"] = _to_storage_status(t.status)
            self._repo.set_doc("plan_tasks", t.task_id, t_payload, citizen_ctx)

        return PlanBundleResponse(
            plan=plan,
            target_type=target_type,
            target_id=resolved_id,
            target_title=plan_payload["target_title"],
            is_discovery_only=is_discovery_only,
            tasks=tasks,
            ready_for_submission=ready,
            readiness_blockers=blockers,
            status_events=self._load_status_events(session.session_id, plan_id, citizen_ctx),
        )

    def _load_status_events(
        self, session_id: str, plan_id: str, ctx: AccessContext
    ) -> List[StatusEvent]:
        rows = self._repo.query_docs(
            "status_events", ctx, filters=[("session_id", "==", session_id)], limit=50
        )
        events = [StatusEvent(**r) for r in rows if r.get("plan_id") == plan_id]
        events.sort(key=lambda e: e.recorded_at)
        return events

    def get_current_plan(self, session: CitizenSession) -> PlanBundleResponse:
        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        plans = self._repo.query_docs(
            "plans",
            citizen_ctx,
            filters=[("session_id", "==", session.session_id)],
            limit=10,
        )
        if not plans:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No application plan found for this session.",
            )
        plans.sort(key=lambda p: str(p.get("updated_at", "")), reverse=True)
        plan_row = plans[0]
        plan = ApplicationPlan(**plan_row)
        target_type: Literal["scheme", "service"] = plan_row.get("target_type", "scheme")
        target_title = plan_row.get("target_title") or {"en-IN": plan.scheme_id}
        is_discovery_only = bool(plan_row.get("is_discovery_only", False))

        task_rows = self._repo.query_docs(
            "plan_tasks",
            citizen_ctx,
            filters=[("session_id", "==", session.session_id)],
            limit=100,
        )
        tasks = [
            PlannerTaskView(
                **{**r, "status": _from_storage_status(str(r.get("status", "PENDING")))}
            )
            for r in task_rows
            if r.get("plan_id") == plan.plan_id
        ]
        tasks.sort(key=lambda t: t.step_number)

        checklist = self._docs.evaluate_readiness(
            session, target_type=target_type, target_id=plan.scheme_id
        )
        missing_count = checklist.summary_counts.get("MISSING", 0) + checklist.summary_counts.get(
            "NEEDS_VERIFICATION", 0
        )
        ready, blockers = self._compute_readiness(
            tasks=tasks,
            missing_docs_count=missing_count,
            elig_verdict=None,
            is_discovery_only=is_discovery_only,
        )
        return PlanBundleResponse(
            plan=plan,
            target_type=target_type,
            target_id=plan.scheme_id,
            target_title=target_title,
            is_discovery_only=is_discovery_only,
            tasks=tasks,
            ready_for_submission=ready,
            readiness_blockers=blockers,
            status_events=self._load_status_events(
                session.session_id, plan.plan_id, citizen_ctx
            ),
        )

    def update_task_status(
        self,
        session: CitizenSession,
        task_id: str,
        new_status: TaskDisplayStatus,
    ) -> PlanBundleResponse:
        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        bundle = self.get_current_plan(session)
        task_map = {t.task_id: t for t in bundle.tasks}
        target = task_map.get(task_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task '{task_id}' not found in current plan.",
            )

        if new_status == "COMPLETED":
            for pid in target.prerequisite_task_ids:
                prereq = task_map.get(pid)
                if prereq and prereq.status != "COMPLETED":
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Cannot complete step {target.step_number} until prerequisite step {prereq.step_number} is completed.",
                    )

        target_row = self._repo.get_doc("plan_tasks", task_id, citizen_ctx) or {}
        target_row["status"] = _to_storage_status(new_status)
        self._repo.set_doc("plan_tasks", task_id, target_row, citizen_ctx)

        # Unblock downstream tasks whose prerequisites are now all COMPLETED
        if new_status == "COMPLETED":
            completed_ids = {t.task_id for t in bundle.tasks if t.status == "COMPLETED"} | {task_id}
            for t in bundle.tasks:
                if t.status == "BLOCKED" and all(p in completed_ids for p in t.prerequisite_task_ids):
                    row = self._repo.get_doc("plan_tasks", t.task_id, citizen_ctx)
                    if row:
                        row["status"] = "PENDING"
                        row["status_reason"] = "Prerequisites completed; ready to perform."
                        self._repo.set_doc("plan_tasks", t.task_id, row, citizen_ctx)

        return self.get_current_plan(session)

    def record_status_event(
        self,
        session: CitizenSession,
        *,
        status_value: PlanStatus,
        reference_number: Optional[str] = None,
    ) -> PlanBundleResponse:
        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        bundle = self.get_current_plan(session)
        now = datetime.now(timezone.utc)
        evt = StatusEvent(
            event_id=f"evt_{uuid.uuid4().hex[:14]}",
            session_id=session.session_id,
            plan_id=bundle.plan.plan_id,
            status=status_value,
            provenance="citizen_self_reported",
            masked_reference_number=mask_reference_number(reference_number),
            recorded_at=now,
        )
        self._repo.set_doc(
            "status_events", evt.event_id, evt.model_dump(mode="json"), citizen_ctx
        )

        plan_row = self._repo.get_doc("plans", bundle.plan.plan_id, citizen_ctx)
        if plan_row:
            plan_row["status"] = status_value.value
            plan_row["updated_at"] = now
            self._repo.set_doc("plans", bundle.plan.plan_id, plan_row, citizen_ctx)

        return self.get_current_plan(session)

    def get_helper_share_summary(self, session: CitizenSession) -> HelperShareSummary:
        bundle = self.get_current_plan(session)
        title = bundle.target_title.get(session.locale) or bundle.target_title.get("en-IN") or bundle.target_id
        items = [
            {
                "step": str(t.step_number),
                "title": t.title.get(session.locale) or t.title.get("en-IN") or t.task_id,
                "status": t.status,
            }
            for t in bundle.tasks
        ]
        urls = list(dict.fromkeys(t.portal_url for t in bundle.tasks if t.portal_url))
        return HelperShareSummary(
            target_title=title,
            scheme_version_id=bundle.plan.scheme_version_id,
            checklist_items=items,
            official_portal_urls=urls,
        )
