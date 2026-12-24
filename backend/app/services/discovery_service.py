"""Unified multilingual retrieval & relevance ranking over published schemes and services."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Sequence

from pydantic import BaseModel, Field

from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.services.intent_service import ExtractedIntent


class DiscoveryMatch(BaseModel):
    """Grounded scheme or government service discovery result."""

    record_type: Literal["scheme", "service"]
    record_id: str
    canonical_slug: str
    title: Dict[str, str] = Field(default_factory=dict)
    summary: Dict[str, str] = Field(default_factory=dict)
    sector_or_category: str
    jurisdiction_state: str = "ALL"
    lifecycle_status: str
    verification_status: str = "REVIEWED"
    source_ids: List[str] = Field(default_factory=list)
    official_urls: List[str] = Field(default_factory=list)
    relevance_score: float
    relevance_reasons: List[str] = Field(default_factory=list)
    related_service_ids: List[str] = Field(default_factory=list)


class UnifiedDiscoveryResponse(BaseModel):
    """Response from POST /api/v1/discovery/query."""

    status: Literal[
        "MATCHES_FOUND",
        "NEEDS_CLARIFICATION",
        "NO_MATCH",
        "EMPTY_CATALOGUE",
    ]
    intent: ExtractedIntent
    schemes: List[DiscoveryMatch] = Field(default_factory=list)
    services: List[DiscoveryMatch] = Field(default_factory=list)
    clarification_prompt: Optional[str] = None
    notice: str = (
        "Preliminary discovery only. AI-inferred facts are not confirmed, and official eligibility requires deterministic screening."
    )


def _extract_localized_map(field_val: Any) -> Dict[str, str]:
    if isinstance(field_val, dict):
        translations = field_val.get("translations")
        if isinstance(translations, dict):
            return {str(k): str(v) for k, v in translations.items()}
        return {str(k): str(v) for k, v in field_val.items() if isinstance(v, str)}
    if isinstance(field_val, str) and field_val.strip():
        return {"en-IN": field_val.strip()}
    return {}


def _build_searchable_blob(row: Dict[str, Any]) -> str:
    parts: List[str] = [
        str(row.get("canonical_slug", "")),
        str(row.get("sector", "")),
        str(row.get("service_category", "")),
        str(row.get("department", "")),
    ]
    for field in ("title", "name", "short_description", "purpose"):
        parts.extend(_extract_localized_map(row.get(field)).values())
    for tag in row.get("tags") or []:
        parts.append(str(tag))
    return " ".join(parts).lower()


class UnifiedDiscoveryService:
    """Retrieves & ranks only published, unexpired schemes and services with scheme-service links."""

    def __init__(
        self,
        repo: FirestoreRepository,
        *,
        allow_synthetic_in_tests: bool = False,
    ) -> None:
        self._repo = repo
        self._allow_synthetic = allow_synthetic_in_tests

    def _load_published(self, collection: str, ctx: AccessContext) -> List[Dict[str, Any]]:
        rows = self._repo.query_docs(collection, ctx, limit=200)
        return [
            to_public_view(row)
            for row in rows
            if is_publicly_visible(row, allow_synthetic=self._allow_synthetic)
        ]

    def _load_source_urls(self, source_ids: Sequence[str], ctx: AccessContext) -> List[str]:
        sys_ctx = AccessContext(actor_role="system", user_id="discovery_service")
        urls: List[str] = []
        for sid in source_ids[:5]:
            doc = self._repo.get_doc("sources", sid, sys_ctx)
            if doc and doc.get("official_url"):
                urls.append(str(doc["official_url"]))
        return urls

    def _load_scheme_service_links(self, ctx: AccessContext) -> Dict[str, List[str]]:
        sys_ctx = AccessContext(actor_role="system", user_id="discovery_service")
        edges = self._repo.query_docs("prerequisite_edges", sys_ctx, limit=200)
        mapping: Dict[str, List[str]] = {}
        for edge in edges:
            src = str(edge.get("scheme_id") or edge.get("target_scheme_id") or "")
            svc = str(edge.get("service_id") or edge.get("source_service_id") or "")
            if src and svc:
                mapping.setdefault(src, []).append(svc)
        return mapping

    def _score_record(
        self,
        row: Dict[str, Any],
        *,
        record_type: Literal["scheme", "service"],
        intent: ExtractedIntent,
        related_services: List[str],
        ctx: AccessContext,
    ) -> Optional[DiscoveryMatch]:
        score = 0.0
        reasons: List[str] = []

        sector_or_cat = str(
            row.get("sector") or row.get("service_category") or "general"
        )
        jurisdiction = row.get("jurisdiction") or {}
        state_code = str(
            jurisdiction.get("state_code")
            if isinstance(jurisdiction, dict)
            else row.get("state_code", "ALL")
        )

        if record_type == "scheme" and sector_or_cat in intent.sectors:
            score += 3.0
            reasons.append(f"Matches sector: {sector_or_cat}")

        if intent.jurisdiction_state:
            if state_code == intent.jurisdiction_state:
                score += 2.0
                reasons.append(f"Available in {state_code}")
            elif state_code == "ALL":
                score += 1.0
                reasons.append("Central / All-India applicability")

        beneficiaries = row.get("beneficiaries") or []
        if isinstance(beneficiaries, list):
            overlap = [b for b in beneficiaries if b in intent.beneficiary_types]
            if overlap:
                score += 1.5
                reasons.append(f"Beneficiary match: {', '.join(overlap)}")

        blob = _build_searchable_blob(row)
        kw_hits = [kw for kw in intent.keywords if len(kw) >= 2 and kw in blob]
        if kw_hits:
            score += min(4.0, len(kw_hits) * 1.0)
            reasons.append(f"Matched terms: {', '.join(kw_hits[:4])}")

        if record_type == "scheme" and intent.classification in ("SCHEME_DISCOVERY", "COMBINED_NEED") and score > 0:
            score += 0.5
        if record_type == "service" and intent.classification in ("SERVICE_DISCOVERY", "COMBINED_NEED") and score > 0:
            score += 0.5

        if score <= 0.0:
            return None

        title_map = _extract_localized_map(row.get("title") or row.get("name"))
        if not title_map:
            title_map = {"en-IN": str(row.get("canonical_slug", ""))}
        summary_map = _extract_localized_map(
            row.get("short_description") or row.get("purpose")
        )
        source_ids = [str(s) for s in (row.get("source_ids") or [])]

        return DiscoveryMatch(
            record_type=record_type,
            record_id=str(row.get("scheme_id") or row.get("service_id") or row.get("id")),
            canonical_slug=str(row.get("canonical_slug", "")),
            title=title_map,
            summary=summary_map,
            sector_or_category=sector_or_cat,
            jurisdiction_state=state_code,
            lifecycle_status=str(row.get("lifecycle_status", "REVIEWED_DISCOVERY")),
            verification_status="REVIEWED",
            source_ids=source_ids,
            official_urls=self._load_source_urls(source_ids, ctx),
            relevance_score=round(score, 2),
            relevance_reasons=reasons,
            related_service_ids=related_services,
        )

    def discover(
        self,
        intent: ExtractedIntent,
        ctx: AccessContext,
        *,
        limit: int = 8,
    ) -> UnifiedDiscoveryResponse:
        schemes_raw = self._load_published("schemes", ctx)
        services_raw = self._load_published("services", ctx)

        if not schemes_raw and not services_raw:
            return UnifiedDiscoveryResponse(
                status="EMPTY_CATALOGUE",
                intent=intent,
                clarification_prompt=intent.clarifying_question,
            )

        if intent.classification == "UNCLEAR":
            return UnifiedDiscoveryResponse(
                status="NEEDS_CLARIFICATION",
                intent=intent,
                clarification_prompt=intent.clarifying_question
                or "Could you share more detail about the scheme or service you need?",
            )

        edge_map = self._load_scheme_service_links(ctx)

        matched_schemes: List[DiscoveryMatch] = []
        for row in schemes_raw:
            sid = str(row.get("scheme_id") or row.get("id") or "")
            match = self._score_record(
                row,
                record_type="scheme",
                intent=intent,
                related_services=edge_map.get(sid, []),
                ctx=ctx,
            )
            if match is not None:
                matched_schemes.append(match)

        matched_services: List[DiscoveryMatch] = []
        linked_svc_ids = {
            svc_id for m in matched_schemes for svc_id in m.related_service_ids
        }
        for row in services_raw:
            svcid = str(row.get("service_id") or row.get("id") or "")
            match = self._score_record(
                row,
                record_type="service",
                intent=intent,
                related_services=[],
                ctx=ctx,
            )
            if match is not None:
                matched_services.append(match)
            elif svcid in linked_svc_ids:
                # Include published prerequisite service linked to a matched scheme
                title_map = _extract_localized_map(row.get("title") or row.get("name"))
                summary_map = _extract_localized_map(row.get("purpose"))
                source_ids = [str(s) for s in (row.get("source_ids") or [])]
                matched_services.append(
                    DiscoveryMatch(
                        record_type="service",
                        record_id=svcid,
                        canonical_slug=str(row.get("canonical_slug", "")),
                        title=title_map or {"en-IN": str(row.get("canonical_slug", ""))},
                        summary=summary_map,
                        sector_or_category=str(row.get("service_category", "general")),
                        lifecycle_status=str(row.get("lifecycle_status", "REVIEWED_DISCOVERY")),
                        verification_status="REVIEWED",
                        source_ids=source_ids,
                        official_urls=self._load_source_urls(source_ids, ctx),
                        relevance_score=1.0,
                        relevance_reasons=["Prerequisite service for matched scheme"],
                    )
                )

        matched_schemes.sort(key=lambda m: m.relevance_score, reverse=True)
        matched_services.sort(key=lambda m: m.relevance_score, reverse=True)

        top_schemes = matched_schemes[:limit]
        top_services = matched_services[:limit]

        if not top_schemes and not top_services:
            return UnifiedDiscoveryResponse(
                status="NO_MATCH",
                intent=intent,
                clarification_prompt=intent.clarifying_question,
            )

        return UnifiedDiscoveryResponse(
            status="MATCHES_FOUND",
            intent=intent,
            schemes=top_schemes,
            services=top_services,
        )
