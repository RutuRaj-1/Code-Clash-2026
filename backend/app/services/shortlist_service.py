"""Session-aware scheme shortlisting, comparison, and grounded scheme/service details."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import CitizenSession, TriStateVerdict
from app.services.eligibility_engine import RuleEvaluationTrace, SchemeEligibilityResult
from app.services.eligibility_service import EligibilityService

ShortlistGroup = Literal[
    "POTENTIALLY_ELIGIBLE",
    "MORE_INFORMATION_REQUIRED",
    "CRITERIA_NOT_MET",
    "DISCOVERY_ONLY",
]


class SourceEvidenceSummary(BaseModel):
    source_id: str
    authority: str = ""
    official_url: Optional[str] = None
    verification_status: str = "PENDING"
    retrieved_at: Optional[str] = None


class LinkedServiceSummary(BaseModel):
    service_id: str
    canonical_slug: str
    title: Dict[str, str] = Field(default_factory=dict)
    service_category: str = "general"
    lifecycle_status: str


class ShortlistItem(BaseModel):
    scheme_id: str
    scheme_version_id: str
    title: Dict[str, str] = Field(default_factory=dict)
    sector: str
    lifecycle_status: str
    group: ShortlistGroup
    completeness_score: float
    is_discovery_only: bool
    satisfied_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    unmet_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    unknown_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    linked_service_ids: List[str] = Field(default_factory=list)
    explanation_summary: str


class ShortlistResponse(BaseModel):
    session_id: str
    selected_scheme_id: Optional[str] = None
    selected_scheme_version_id: Optional[str] = None
    groups: Dict[ShortlistGroup, List[ShortlistItem]]
    total_schemes: int
    disclaimer: str = (
        "Preliminary screening only. Official eligibility and approval rest solely with the government authority."
    )


class SchemeDetailResponse(BaseModel):
    scheme_id: str
    canonical_slug: str
    sector: str
    title: Dict[str, str] = Field(default_factory=dict)
    short_description: Dict[str, str] = Field(default_factory=dict)
    jurisdiction: Dict[str, Any] = Field(default_factory=dict)
    beneficiaries: List[str] = Field(default_factory=list)
    benefit: Optional[Dict[str, Any]] = None
    application_channels: List[str] = Field(default_factory=list)
    application_steps: List[Dict[str, Any]] = Field(default_factory=list)
    required_doc_group_ids: List[str] = Field(default_factory=list)
    linked_services: List[LinkedServiceSummary] = Field(default_factory=list)
    sources: List[SourceEvidenceSummary] = Field(default_factory=list)
    active_version_id: str
    active_version_number: Optional[int] = None
    last_reviewed_at: Optional[str] = None
    lifecycle_status: str
    is_discovery_only: bool
    eligibility: Optional[SchemeEligibilityResult] = None
    disclaimer: str = (
        "Informational civic guidance only. Official decisions rest solely with government authorities."
    )


class ServiceDetailResponse(BaseModel):
    service_id: str
    canonical_slug: str
    service_category: str
    department: str = ""
    title: Dict[str, str] = Field(default_factory=dict)
    purpose: Dict[str, str] = Field(default_factory=dict)
    requirements: List[str] = Field(default_factory=list)
    fees: Optional[Dict[str, Any]] = None
    processing_time: Optional[Dict[str, Any]] = None
    official_channels: List[str] = Field(default_factory=list)
    application_steps: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[SourceEvidenceSummary] = Field(default_factory=list)
    active_version_id: str
    lifecycle_status: str
    disclaimer: str = (
        "Informational civic guidance only. Fees, processing times, and procedures are subject to official authority updates."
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


class ShortlistAndDetailService:
    """Builds grouped shortlists and grounded scheme/service detail views."""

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

    def _load_sources(
        self, source_ids: List[str], ctx: AccessContext
    ) -> List[SourceEvidenceSummary]:
        out: List[SourceEvidenceSummary] = []
        for sid in source_ids[:10]:
            doc = self._repo.get_doc("sources", sid, ctx)
            if doc:
                out.append(
                    SourceEvidenceSummary(
                        source_id=sid,
                        authority=str(doc.get("authority", "")),
                        official_url=str(doc["official_url"]) if doc.get("official_url") else None,
                        verification_status=str(doc.get("verification_status", "PENDING")),
                        retrieved_at=str(doc.get("retrieved_at")) if doc.get("retrieved_at") else None,
                    )
                )
        return out

    def _load_linked_services(
        self, scheme_id: str, ctx: AccessContext
    ) -> List[LinkedServiceSummary]:
        sys_ctx = AccessContext(actor_role="system", user_id="shortlist_service")
        edges = self._repo.query_docs("prerequisite_edges", sys_ctx, limit=200)
        svc_ids: List[str] = []
        for edge in edges:
            src = str(edge.get("scheme_id") or edge.get("target_scheme_id") or "")
            svc = str(edge.get("service_id") or edge.get("source_service_id") or "")
            if src == scheme_id and svc and svc not in svc_ids:
                svc_ids.append(svc)

        summaries: List[LinkedServiceSummary] = []
        for svcid in svc_ids:
            row = self._repo.get_doc("services", svcid, ctx)
            if row and is_publicly_visible(row, allow_synthetic=self._allow_synthetic):
                pub = to_public_view(row)
                summaries.append(
                    LinkedServiceSummary(
                        service_id=svcid,
                        canonical_slug=str(pub.get("canonical_slug", "")),
                        title=_loc_map(pub.get("title") or pub.get("name")),
                        service_category=str(pub.get("service_category", "general")),
                        lifecycle_status=str(pub.get("lifecycle_status", "REVIEWED_DISCOVERY")),
                    )
                )
        return summaries

    def build_shortlist(self, session: CitizenSession) -> ShortlistResponse:
        summary = self._elig.evaluate(session)
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        sys_ctx = AccessContext(actor_role="system", user_id="shortlist_service")
        edges = self._repo.query_docs("prerequisite_edges", sys_ctx, limit=200)
        edge_map: Dict[str, List[str]] = {}
        for edge in edges:
            src = str(edge.get("scheme_id") or edge.get("target_scheme_id") or "")
            svc = str(edge.get("service_id") or edge.get("source_service_id") or "")
            if src and svc:
                edge_map.setdefault(src, []).append(svc)

        groups: Dict[ShortlistGroup, List[ShortlistItem]] = {
            "POTENTIALLY_ELIGIBLE": [],
            "MORE_INFORMATION_REQUIRED": [],
            "CRITERIA_NOT_MET": [],
            "DISCOVERY_ONLY": [],
        }

        all_results = [
            *summary.eligible,
            *summary.needs_info,
            *summary.unmet,
            *summary.discovery_only,
        ]
        for res in all_results:
            scheme_doc = self._repo.get_doc("schemes", res.scheme_id, cat_ctx) or {}
            sector = str(scheme_doc.get("sector", "general"))
            total_rules = len(res.satisfied_rules) + len(res.unmet_rules) + len(res.unknown_rules)
            completeness = round(
                (len(res.satisfied_rules) + len(res.unmet_rules)) / max(1, total_rules), 2
            )

            if res.is_discovery_only:
                grp: ShortlistGroup = "DISCOVERY_ONLY"
                expl = "Discovery-only record; complete eligibility workflow rules are not published."
            elif res.verdict == TriStateVerdict.PASS:
                grp = "POTENTIALLY_ELIGIBLE"
                expl = f"All {len(res.satisfied_rules)} evaluated criteria passed preliminary screening."
            elif res.verdict == TriStateVerdict.FAIL:
                grp = "CRITERIA_NOT_MET"
                expl = f"{len(res.unmet_rules)} criterion/criteria not met based on confirmed facts."
            else:
                grp = "MORE_INFORMATION_REQUIRED"
                expl = f"{len(res.unknown_rules)} criterion/criteria require additional confirmed facts."

            groups[grp].append(
                ShortlistItem(
                    scheme_id=res.scheme_id,
                    scheme_version_id=res.scheme_version_id,
                    title=res.title,
                    sector=sector,
                    lifecycle_status=res.lifecycle_status,
                    group=grp,
                    completeness_score=completeness,
                    is_discovery_only=res.is_discovery_only,
                    satisfied_rules=res.satisfied_rules,
                    unmet_rules=res.unmet_rules,
                    unknown_rules=res.unknown_rules,
                    linked_service_ids=edge_map.get(res.scheme_id, []),
                    explanation_summary=expl,
                )
            )

        for grp_items in groups.values():
            grp_items.sort(
                key=lambda item: (
                    0 if item.lifecycle_status == "WORKFLOW_READY" else 1,
                    -item.completeness_score,
                    item.scheme_id,
                )
            )

        return ShortlistResponse(
            session_id=session.session_id,
            selected_scheme_id=session.selected_scheme_id,
            selected_scheme_version_id=session.selected_scheme_version_id,
            groups=groups,
            total_schemes=len(all_results),
        )

    def get_scheme_detail(
        self,
        scheme_id: str,
        session: Optional[CitizenSession] = None,
    ) -> SchemeDetailResponse:
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        raw = self._repo.get_doc("schemes", scheme_id, cat_ctx)
        if raw is None or not is_publicly_visible(raw, allow_synthetic=self._allow_synthetic):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published scheme not found.",
            )

        pub = to_public_view(raw)
        ver_id = str(pub.get("active_version_id") or "")
        sys_ctx = AccessContext(actor_role="system", user_id="shortlist_service")
        ver_doc = self._repo.get_doc("scheme_versions", ver_id, sys_ctx) if ver_id else {}
        ver_doc = ver_doc or {}
        snapshot = ver_doc.get("snapshot") if isinstance(ver_doc.get("snapshot"), dict) else {}

        elig_result: Optional[SchemeEligibilityResult] = None
        if session is not None:
            ev_summary = self._elig.evaluate(session, scheme_ids=[scheme_id])
            combined = [
                *ev_summary.eligible,
                *ev_summary.needs_info,
                *ev_summary.unmet,
                *ev_summary.discovery_only,
            ]
            elig_result = combined[0] if combined else None

        source_ids = [str(s) for s in (pub.get("source_ids") or [])]
        return SchemeDetailResponse(
            scheme_id=scheme_id,
            canonical_slug=str(pub.get("canonical_slug", "")),
            sector=str(pub.get("sector", "general")),
            title=_loc_map(pub.get("title")),
            short_description=_loc_map(pub.get("short_description")),
            jurisdiction=pub.get("jurisdiction") or {},
            beneficiaries=[str(b) for b in (pub.get("beneficiaries") or [])],
            benefit=pub.get("benefit"),
            application_channels=[str(c) for c in (pub.get("application_channels") or [])],
            application_steps=list(ver_doc.get("application_steps") or snapshot.get("application_steps") or pub.get("application_steps") or []),
            required_doc_group_ids=[str(d) for d in (ver_doc.get("required_doc_group_ids") or ver_doc.get("document_group_ids") or snapshot.get("required_doc_group_ids") or snapshot.get("document_group_ids") or [])],
            linked_services=self._load_linked_services(scheme_id, cat_ctx),
            sources=self._load_sources(source_ids, cat_ctx),
            active_version_id=ver_id,
            active_version_number=pub.get("active_version_number"),
            last_reviewed_at=str(pub.get("last_reviewed_at")) if pub.get("last_reviewed_at") else None,
            lifecycle_status=str(pub.get("lifecycle_status", "REVIEWED_DISCOVERY")),
            is_discovery_only=str(pub.get("lifecycle_status")) != "WORKFLOW_READY",
            eligibility=elig_result,
        )

    def get_service_detail(self, service_id: str) -> ServiceDetailResponse:
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        raw = self._repo.get_doc("services", service_id, cat_ctx)
        if raw is None or not is_publicly_visible(raw, allow_synthetic=self._allow_synthetic):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published government service not found.",
            )

        pub = to_public_view(raw)
        ver_id = str(pub.get("active_version_id") or "")
        sys_ctx = AccessContext(actor_role="system", user_id="shortlist_service")
        ver_doc = self._repo.get_doc("service_versions", ver_id, sys_ctx) if ver_id else {}
        ver_doc = ver_doc or {}
        source_ids = [str(s) for s in (pub.get("source_ids") or [])]

        return ServiceDetailResponse(
            service_id=service_id,
            canonical_slug=str(pub.get("canonical_slug", "")),
            service_category=str(pub.get("service_category", "general")),
            department=str(pub.get("department", "")),
            title=_loc_map(pub.get("title") or pub.get("name")),
            purpose=_loc_map(pub.get("purpose") or pub.get("short_description")),
            requirements=[str(r) for r in (pub.get("requirements") or [])],
            fees=pub.get("fees"),
            processing_time=pub.get("processing_time"),
            official_channels=[str(c) for c in (pub.get("official_channels") or pub.get("application_channels") or [])],
            application_steps=list(ver_doc.get("application_steps") or pub.get("application_steps") or []),
            sources=self._load_sources(source_ids, cat_ctx),
            active_version_id=ver_id,
            lifecycle_status=str(pub.get("lifecycle_status", "REVIEWED_DISCOVERY")),
        )

    def select_scheme(self, session: CitizenSession, scheme_id: str) -> SchemeDetailResponse:
        detail = self.get_scheme_detail(scheme_id, session=session)
        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        row = self._repo.get_doc("sessions", session.session_id, ctx)
        if row is not None:
            row["selected_scheme_id"] = scheme_id
            row["selected_scheme_version_id"] = detail.active_version_id
            row["updated_at"] = datetime.now(timezone.utc)
            self._repo.set_doc("sessions", session.session_id, row, ctx)
        return detail

    def compare_schemes(
        self, scheme_ids: List[str], session: CitizenSession
    ) -> List[SchemeDetailResponse]:
        unique_ids = list(dict.fromkeys(scheme_ids))
        if len(unique_ids) > 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At most 3 schemes may be compared side-by-side.",
            )
        return [self.get_scheme_detail(sid, session=session) for sid in unique_ids]
