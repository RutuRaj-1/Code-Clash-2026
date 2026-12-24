"""Deterministic document readiness (ALL/ANY + rules) and prerequisite graph resolver."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Set

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.documents import DocumentGroup, DocumentType, PrerequisiteEdge
from app.schemas.session import CitizenSession, ConfirmedFact, TriStateVerdict
from app.services.eligibility_engine import evaluate_rule_node

DocStatus = Literal[
    "AVAILABLE",
    "MISSING",
    "CONDITIONAL",
    "NEEDS_VERIFICATION",
    "NOT_APPLICABLE",
]


class DocumentMemberStatus(BaseModel):
    doc_type_id: str
    title: Dict[str, str] = Field(default_factory=dict)
    category: str = "other"
    is_mandatory: bool = True
    status: DocStatus
    issuing_service_id: Optional[str] = None
    generated_during_application: bool = False
    reason: str = ""


class DocumentGroupEvaluation(BaseModel):
    group_id: str
    logic: Literal["ALL", "ANY"]
    title: Dict[str, str] = Field(default_factory=dict)
    group_satisfied: bool
    members: List[DocumentMemberStatus] = Field(default_factory=list)


class ResolutionStep(BaseModel):
    step_order: int
    service_id: str
    title: Dict[str, str] = Field(default_factory=dict)
    edge_type: str
    resolves_doc_type_ids: List[str] = Field(default_factory=list)
    service_available: bool = True
    official_channels: List[str] = Field(default_factory=list)
    requirements: List[str] = Field(default_factory=list)
    fees: Optional[Dict[str, Any]] = None
    processing_time: Optional[Dict[str, Any]] = None
    unavailable_reason: Optional[str] = None


class DocumentChecklistResponse(BaseModel):
    session_id: str
    target_type: Literal["scheme", "service"]
    target_id: str
    target_title: Dict[str, str] = Field(default_factory=dict)
    groups: List[DocumentGroupEvaluation] = Field(default_factory=list)
    summary_counts: Dict[str, int] = Field(default_factory=dict)
    resolution_timeline: List[ResolutionStep] = Field(default_factory=list)
    cycle_detected: bool = False
    cycle_warnings: List[str] = Field(default_factory=list)
    notice: str = (
        "Document readiness is informational only. Only verified catalogue alternatives and official services are shown."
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


class DocumentReadinessService:
    """Evaluates ALL/ANY conditional document groups and resolves prerequisite service DAGs."""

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
            "facts", ctx, filters=[("session_id", "==", session_id)], limit=200
        )
        out: Dict[str, ConfirmedFact] = {}
        for row in rows:
            fact = ConfirmedFact(**row)
            if fact.explicit_confirmation:
                out[fact.fact_key] = fact
        return out

    def _load_possession_map(
        self, session_id: str, ctx: AccessContext
    ) -> Dict[str, str]:
        rows = self._repo.query_docs(
            "document_checks", ctx, filters=[("session_id", "==", session_id)], limit=200
        )
        pos: Dict[str, str] = {}
        for row in rows:
            if row.get("record_kind") == "possession" and row.get("doc_type_id"):
                pos[str(row["doc_type_id"])] = str(row.get("possession_status", "MISSING"))
        return pos

    def set_possession(
        self,
        session: CitizenSession,
        *,
        doc_type_id: str,
        possession_status: Literal["AVAILABLE", "MISSING", "NEEDS_VERIFICATION"],
        target_type: Optional[Literal["scheme", "service"]] = None,
        target_id: Optional[str] = None,
    ) -> DocumentChecklistResponse:
        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        doc_id = f"{session.session_id}__pos__{doc_type_id}"
        self._repo.set_doc(
            "document_checks",
            doc_id,
            {
                "check_id": doc_id,
                "session_id": session.session_id,
                "record_kind": "possession",
                "doc_type_id": doc_type_id,
                "possession_status": possession_status,
                "updated_at": datetime.now(timezone.utc),
            },
            ctx,
        )
        return self.evaluate_readiness(session, target_type=target_type, target_id=target_id)

    def _resolve_dependencies(
        self,
        missing_doc_ids: List[str],
        cat_ctx: AccessContext,
        doc_types_map: Dict[str, DocumentType],
        docs_needing_correction: Optional[Set[str]] = None,
    ) -> tuple[List[ResolutionStep], bool, List[str]]:
        sys_ctx = AccessContext(actor_role="system", user_id="document_readiness_service")
        edges_raw = self._repo.query_docs("prerequisite_edges", sys_ctx, limit=300)
        edges: List[PrerequisiteEdge] = []
        for e in edges_raw:
            try:
                edges.append(PrerequisiteEdge(**e))
            except Exception:
                continue

        # Map doc_type_id -> issuing/fixing (service_id, edge_type, priority)
        doc_to_svc: Dict[str, List[tuple[str, str, int]]] = {}
        svc_to_prereq: Dict[str, List[tuple[str, str, int]]] = {}
        for edge in edges:
            if edge.source_entity_type == "document":
                doc_to_svc.setdefault(edge.source_entity_id, []).append(
                    (edge.target_service_id, edge.edge_type.value, edge.priority)
                )
            elif edge.required_doc_type_id:
                doc_to_svc.setdefault(edge.required_doc_type_id, []).append(
                    (edge.target_service_id, edge.edge_type.value, edge.priority)
                )
            if edge.source_entity_type == "service":
                # source_entity_id depends on target_service_id (prerequisite)
                svc_to_prereq.setdefault(edge.source_entity_id, []).append(
                    (edge.target_service_id, edge.edge_type.value, edge.priority)
                )

        # Fallback to DocumentType.issuing_service_id if no explicit edge
        for doc_id in missing_doc_ids:
            if doc_id not in doc_to_svc:
                dt = doc_types_map.get(doc_id)
                if dt and dt.issuing_service_id:
                    doc_to_svc[doc_id] = [(dt.issuing_service_id, "ISSUES", 1)]

        ordered_services: List[str] = []
        svc_edge_type: Dict[str, str] = {}
        svc_resolves_docs: Dict[str, List[str]] = {}
        visited: Set[str] = set()
        visiting: Set[str] = set()
        cycle_detected = False
        cycle_warnings: List[str] = []

        def dfs(svc_id: str, edge_type: str, doc_id: Optional[str]) -> None:
            nonlocal cycle_detected
            if doc_id:
                svc_resolves_docs.setdefault(svc_id, [])
                if doc_id not in svc_resolves_docs[svc_id]:
                    svc_resolves_docs[svc_id].append(doc_id)
            svc_edge_type.setdefault(svc_id, edge_type)

            if svc_id in visited:
                return
            if svc_id in visiting:
                cycle_detected = True
                cycle_warnings.append(
                    f"Dependency cycle detected involving service '{svc_id}'; cycle broken safely."
                )
                return

            visiting.add(svc_id)
            prereqs = sorted(svc_to_prereq.get(svc_id, []), key=lambda x: x[2])
            for prereq_svc, p_edge_type, _ in prereqs:
                dfs(prereq_svc, p_edge_type, None)
            visiting.remove(svc_id)
            visited.add(svc_id)
            ordered_services.append(svc_id)

        correction_set = docs_needing_correction or set()
        for doc_id in missing_doc_ids:
            candidates = sorted(doc_to_svc.get(doc_id, []), key=lambda x: x[2])
            for svc_id, e_type, _ in candidates:
                if e_type == "CORRECTS" and doc_id not in correction_set:
                    continue
                dfs(svc_id, e_type, doc_id)

        steps: List[ResolutionStep] = []
        for idx, svc_id in enumerate(ordered_services, start=1):
            raw_svc = self._repo.get_doc("services", svc_id, cat_ctx)
            if raw_svc and is_publicly_visible(raw_svc, allow_synthetic=self._allow_synthetic):
                pub = to_public_view(raw_svc)
                steps.append(
                    ResolutionStep(
                        step_order=idx,
                        service_id=svc_id,
                        title=_loc_map(pub.get("title") or pub.get("name")),
                        edge_type=svc_edge_type.get(svc_id, "ISSUES"),
                        resolves_doc_type_ids=svc_resolves_docs.get(svc_id, []),
                        service_available=True,
                        official_channels=[
                            str(c)
                            for c in (
                                pub.get("official_channels")
                                or pub.get("application_channels")
                                or []
                            )
                        ],
                        requirements=[str(r) for r in (pub.get("requirements") or [])],
                        fees=pub.get("fees"),
                        processing_time=pub.get("processing_time"),
                    )
                )
            else:
                steps.append(
                    ResolutionStep(
                        step_order=idx,
                        service_id=svc_id,
                        title={"en-IN": svc_id},
                        edge_type=svc_edge_type.get(svc_id, "ISSUES"),
                        resolves_doc_type_ids=svc_resolves_docs.get(svc_id, []),
                        service_available=False,
                        unavailable_reason="Official service details are not yet published or verified.",
                    )
                )

        return steps, cycle_detected, cycle_warnings

    def evaluate_readiness(
        self,
        session: CitizenSession,
        *,
        target_type: Optional[Literal["scheme", "service"]] = None,
        target_id: Optional[str] = None,
    ) -> DocumentChecklistResponse:
        resolved_type: Literal["scheme", "service"] = target_type or "scheme"
        resolved_id = target_id or session.selected_scheme_id
        if not resolved_id:
            return DocumentChecklistResponse(
                session_id=session.session_id,
                target_type=resolved_type,
                target_id="",
                target_title={"en-IN": "No scheme or service selected"},
            )

        citizen_ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        sys_ctx = AccessContext(actor_role="system", user_id="document_readiness_service")

        collection = "schemes" if resolved_type == "scheme" else "services"
        ver_collection = "scheme_versions" if resolved_type == "scheme" else "service_versions"
        raw_target = self._repo.get_doc(collection, resolved_id, cat_ctx)
        if raw_target is None or not is_publicly_visible(
            raw_target, allow_synthetic=self._allow_synthetic
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Published {resolved_type} '{resolved_id}' not found.",
            )

        pub_target = to_public_view(raw_target)
        ver_id = str(pub_target.get("active_version_id") or "")
        ver_doc = self._repo.get_doc(ver_collection, ver_id, sys_ctx) if ver_id else {}
        ver_doc = ver_doc or {}
        snapshot = ver_doc.get("snapshot") if isinstance(ver_doc.get("snapshot"), dict) else {}

        group_ids = list(
            ver_doc.get("required_doc_group_ids")
            or ver_doc.get("document_group_ids")
            or snapshot.get("required_doc_group_ids")
            or snapshot.get("document_group_ids")
            or pub_target.get("required_doc_group_ids")
            or pub_target.get("document_group_ids")
            or []
        )
        confirmed_facts = self._load_confirmed_facts(session.session_id, citizen_ctx)
        possession_map = self._load_possession_map(session.session_id, citizen_ctx)

        doc_types_map: Dict[str, DocumentType] = {}
        group_evals: List[DocumentGroupEvaluation] = []
        missing_or_unverified_docs: List[str] = []
        docs_needing_correction: Set[str] = set()
        counts: Dict[str, int] = {
            "AVAILABLE": 0,
            "MISSING": 0,
            "CONDITIONAL": 0,
            "NEEDS_VERIFICATION": 0,
            "NOT_APPLICABLE": 0,
        }

        for gid in group_ids:
            g_raw = self._repo.get_doc("document_groups", gid, sys_ctx)
            if not g_raw:
                continue
            group = DocumentGroup(**g_raw)

            group_cond = TriStateVerdict.PASS
            if group.condition_rule is not None:
                group_cond, _ = evaluate_rule_node(group.condition_rule, confirmed_facts)

            member_statuses: List[DocumentMemberStatus] = []
            for member in group.members:
                dt_raw = self._repo.get_doc("document_types", member.doc_type_id, sys_ctx)
                dt = DocumentType(**dt_raw) if dt_raw else None
                if dt:
                    doc_types_map[member.doc_type_id] = dt

                if group_cond == TriStateVerdict.FAIL:
                    st: DocStatus = "NOT_APPLICABLE"
                    reason = "Group condition not applicable based on confirmed facts."
                else:
                    mem_cond = TriStateVerdict.PASS
                    if member.condition_rule is not None:
                        mem_cond, _ = evaluate_rule_node(
                            member.condition_rule, confirmed_facts
                        )
                    if mem_cond == TriStateVerdict.FAIL:
                        st = "NOT_APPLICABLE"
                        reason = "Document not required for your confirmed profile."
                    elif group_cond == TriStateVerdict.UNKNOWN or mem_cond == TriStateVerdict.UNKNOWN:
                        poss = possession_map.get(member.doc_type_id)
                        st = "AVAILABLE" if poss == "AVAILABLE" else "CONDITIONAL"
                        reason = "May be required depending on unresolved profile details."
                    else:
                        poss = possession_map.get(member.doc_type_id)
                        if poss == "AVAILABLE":
                            st = "AVAILABLE"
                            reason = "Confirmed available by citizen."
                        elif poss == "NEEDS_VERIFICATION":
                            st = "NEEDS_VERIFICATION"
                            reason = "Marked as needing renewal or verification."
                        else:
                            st = "MISSING"
                            reason = "Required document not yet confirmed available."

                member_statuses.append(
                    DocumentMemberStatus(
                        doc_type_id=member.doc_type_id,
                        title=dict(dt.name.translations) if dt else {"en-IN": member.doc_type_id},
                        category=dt.category if dt else "other",
                        is_mandatory=member.is_mandatory,
                        status=st,
                        issuing_service_id=dt.issuing_service_id if dt else None,
                        generated_during_application=(
                            dt.generated_during_application if dt else False
                        ),
                        reason=reason,
                    )
                )

            if group.logic == "ANY":
                satisfied = any(
                    m.status in ("AVAILABLE", "NOT_APPLICABLE") for m in member_statuses
                )
            else:
                satisfied = all(
                    m.status in ("AVAILABLE", "NOT_APPLICABLE") or not m.is_mandatory
                    for m in member_statuses
                )

            is_correction_group = (
                group.condition_rule is not None
                and group_cond == TriStateVerdict.PASS
                and "aadhaar" in group.group_id.lower()
            )
            for m in member_statuses:
                if group.logic == "ANY" and satisfied and m.status in ("MISSING", "CONDITIONAL"):
                    counts["NOT_APPLICABLE"] += 1
                    continue
                counts[m.status] += 1
                if m.status in ("MISSING", "NEEDS_VERIFICATION"):
                    missing_or_unverified_docs.append(m.doc_type_id)
                    if m.status == "NEEDS_VERIFICATION" or is_correction_group:
                        docs_needing_correction.add(m.doc_type_id)

            group_evals.append(
                DocumentGroupEvaluation(
                    group_id=group.group_id,
                    logic=group.logic,
                    title=dict(group.title.translations),
                    group_satisfied=satisfied,
                    members=member_statuses,
                )
            )

        # If target is an independent service with no doc groups, check service->service prerequisites
        timeline, cycle_detected, cycle_warnings = self._resolve_dependencies(
            missing_or_unverified_docs,
            cat_ctx,
            doc_types_map,
            docs_needing_correction=docs_needing_correction,
        )

        return DocumentChecklistResponse(
            session_id=session.session_id,
            target_type=resolved_type,
            target_id=resolved_id,
            target_title=_loc_map(pub_target.get("title") or pub_target.get("name")),
            groups=group_evals,
            summary_counts=counts,
            resolution_timeline=timeline,
            cycle_detected=cycle_detected,
            cycle_warnings=cycle_warnings,
        )
