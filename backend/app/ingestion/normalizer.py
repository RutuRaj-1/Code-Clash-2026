"""DRAFT-only normalizer, canonical ID generator, and cross-sector deduplicator."""

import re
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Tuple

from app.ingestion.extractors import ExtractedDocument
from app.ingestion.manifest import SourceManifestEntry
from app.schemas.catalogue import (
    ApplicationChannel,
    BenefitDetail,
    GovernmentService,
    JurisdictionScope,
    LifecycleStatus,
    LocalizedText,
    ProcessingTimeInfo,
    Scheme,
    ServiceFeeInfo,
    SnapshotStatus,
    SourceRecord,
    SourceVerificationStatus,
    SourceVersion,
)


def make_canonical_slug(text: str) -> str:
    """Generate a deterministic lowercase ASCII slug."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:120] if len(cleaned) >= 3 else f"record-{cleaned or 'item'}"


def normalize_to_draft_records(
    *,
    entry: SourceManifestEntry,
    extracted: ExtractedDocument,
    content_sha256: str,
    retrieved_at: datetime,
    snapshot_status: SnapshotStatus = SnapshotStatus.LIVE_VERIFIED,
) -> Tuple[SourceRecord, SourceVersion, Scheme | GovernmentService]:
    """Normalize extracted content into DRAFT-only Scheme or GovernmentService."""
    slug = make_canonical_slug(extracted.title or entry.source_id)
    sv_id = f"sv_{entry.source_id}_{content_sha256[:12]}"

    source_rec = SourceRecord(
        source_id=entry.source_id,
        authority=entry.authority,
        official_url=entry.official_url,
        source_type="guidelines" if entry.source_type == "dataset" else entry.source_type,
        verification_status=SourceVerificationStatus.PENDING,
        is_synthetic=entry.is_synthetic,
    )
    source_ver = SourceVersion(
        source_version_id=sv_id,
        source_id=entry.source_id,
        content_sha256=content_sha256,
        retrieved_at=retrieved_at,
        snapshot_status=snapshot_status,
        is_synthetic=entry.is_synthetic,
    )

    if entry.entity_type == "service":
        service_id = f"svc_{slug[:80]}"
        service = GovernmentService(
            service_id=service_id,
            canonical_slug=slug,
            service_category=entry.service_category or "issuance",
            name=LocalizedText(translations={"en-IN": extracted.title[:200]}),
            purpose=LocalizedText(translations={"en-IN": extracted.summary[:400]}),
            department=entry.authority,
            jurisdiction=JurisdictionScope(
                level=entry.jurisdiction_level, state_code=entry.state_code
            ),
            fees=ServiceFeeInfo(
                fee_status="unknown",
                unknown_reason="Not automatically verified from raw source; requires human review.",
            ),
            processing_time=ProcessingTimeInfo(
                timeline_status="unknown",
                unknown_reason="Processing timeline requires reviewer confirmation.",
            ),
            official_channels=[ApplicationChannel.OFFICIAL_PORTAL],
            official_portal_url=entry.official_url,
            source_version_ids=[sv_id],
            lifecycle_status=LifecycleStatus.DRAFT,
            is_synthetic=entry.is_synthetic,
        )
        return source_rec, source_ver, service

    sector = entry.sector or "social_welfare"
    scheme_id = f"sch_{sector}_{slug[:64]}"
    scheme = Scheme(
        scheme_id=scheme_id,
        canonical_slug=slug,
        sector=sector,
        title=LocalizedText(translations={"en-IN": extracted.title[:200]}),
        short_description=LocalizedText(translations={"en-IN": extracted.summary[:400]}),
        jurisdiction=JurisdictionScope(
            level=entry.jurisdiction_level, state_code=entry.state_code
        ),
        beneficiaries=["individual"],
        benefits=BenefitDetail(
            benefit_type="unknown",
            amount_status="unknown",
            unknown_reason="Benefit amount/type requires human reviewer verification.",
            summary=LocalizedText(translations={"en-IN": extracted.summary[:400]}),
        ),
        eligibility_summary=LocalizedText(
            translations={"en-IN": "Pending human verification from official source."}
        ),
        application_channels=[ApplicationChannel.OFFICIAL_PORTAL],
        official_portal_url=entry.official_url,
        deadline_status="unknown",
        active_version_id=f"{scheme_id}_v1",
        source_version_ids=[sv_id],
        lifecycle_status=LifecycleStatus.DRAFT,
        last_reviewed_at=datetime.now(timezone.utc),
        is_synthetic=entry.is_synthetic,
    )
    return source_rec, source_ver, scheme


def deduplicate_schemes(
    schemes: Iterable[Scheme],
) -> Tuple[List[Scheme], List[str]]:
    """Deduplicate schemes across sectors by scheme_id and canonical_slug."""
    seen_ids: Dict[str, str] = {}
    seen_slugs: Dict[str, str] = {}
    unique: List[Scheme] = []
    duplicates: List[str] = []

    for scheme in schemes:
        if scheme.scheme_id in seen_ids or scheme.canonical_slug in seen_slugs:
            duplicates.append(scheme.scheme_id)
            continue
        seen_ids[scheme.scheme_id] = scheme.sector
        seen_slugs[scheme.canonical_slug] = scheme.sector
        unique.append(scheme)
    return unique, duplicates


def deduplicate_services(
    services: Iterable[GovernmentService],
) -> Tuple[List[GovernmentService], List[str]]:
    """Deduplicate government services by service_id and canonical_slug."""
    seen_ids: set[str] = set()
    seen_slugs: set[str] = set()
    unique: List[GovernmentService] = []
    duplicates: List[str] = []

    for svc in services:
        if svc.service_id in seen_ids or svc.canonical_slug in seen_slugs:
            duplicates.append(svc.service_id)
            continue
        seen_ids.add(svc.service_id)
        seen_slugs.add(svc.canonical_slug)
        unique.append(svc)
    return unique, duplicates
