"""End-to-end ingestion orchestration, validation, and coverage reporting."""

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from app.domain.taxonomy import SECTORS, TARGET_DISTINCT_SERVICES, TARGET_TOTAL_SCHEMES
from app.ingestion.extractors import extract_by_content_type
from app.ingestion.fetcher import FetchResult, SafeHttpFetcher
from app.ingestion.manifest import SourceManifest
from app.ingestion.normalizer import (
    deduplicate_schemes,
    deduplicate_services,
    normalize_to_draft_records,
)
from app.schemas.catalogue import (
    GovernmentService,
    LifecycleStatus,
    Scheme,
    SourceRecord,
    SourceVersion,
)
from app.schemas.documents import DocumentGroup, DocumentType, PrerequisiteEdge
from app.schemas.integrity import validate_knowledge_base_integrity


@dataclass
class IngestionReport:
    """Summary of an ingestion or dry-run validation pass."""

    total_manifest_entries: int = 0
    fetched_count: int = 0
    inaccessible_sources: List[Dict[str, str]] = field(default_factory=list)
    duplicate_scheme_ids: List[str] = field(default_factory=list)
    duplicate_service_ids: List[str] = field(default_factory=list)
    schemes: List[Scheme] = field(default_factory=list)
    services: List[GovernmentService] = field(default_factory=list)
    sources: List[SourceRecord] = field(default_factory=list)
    source_versions: List[SourceVersion] = field(default_factory=list)


def run_manifest_ingestion(
    manifest: SourceManifest,
    *,
    fetcher: Optional[SafeHttpFetcher] = None,
    limit: Optional[int] = None,
) -> IngestionReport:
    """Fetch, extract, normalize to DRAFT, and deduplicate manifest entries."""
    http_fetcher = fetcher or SafeHttpFetcher()
    report = IngestionReport(total_manifest_entries=len(manifest.entries))

    raw_schemes: List[Scheme] = []
    raw_services: List[GovernmentService] = []

    entries = manifest.entries[:limit] if limit is not None else manifest.entries
    for entry in entries:
        result: FetchResult = http_fetcher.fetch(
            str(entry.official_url), rate_limit_seconds=entry.rate_limit_seconds
        )
        if result.status != "fetched" or result.retrieved_at is None:
            report.inaccessible_sources.append(
                {
                    "source_id": entry.source_id,
                    "url": str(entry.official_url),
                    "status": result.status,
                    "detail": result.detail or "",
                }
            )
            continue

        report.fetched_count += 1
        sv_id = f"sv_{entry.source_id}_{result.content_sha256[:12]}"
        extracted = extract_by_content_type(
            result.raw_bytes,
            content_type=result.content_type,
            source_url=result.url,
            source_version_id=sv_id,
            content_sha256=result.content_sha256,
            source_type=entry.source_type,
        )
        src_rec, src_ver, entity = normalize_to_draft_records(
            entry=entry,
            extracted=extracted,
            content_sha256=result.content_sha256,
            retrieved_at=result.retrieved_at,
        )
        report.sources.append(src_rec)
        report.source_versions.append(src_ver)
        if isinstance(entity, Scheme):
            raw_schemes.append(entity)
        else:
            raw_services.append(entity)

    report.schemes, report.duplicate_scheme_ids = deduplicate_schemes(raw_schemes)
    report.services, report.duplicate_service_ids = deduplicate_services(raw_services)
    return report


def build_coverage_report(
    schemes: List[Scheme],
    services: List[GovernmentService],
) -> Dict[str, object]:
    """Compute sector-wise scheme counts and 100-service coverage metrics."""
    by_sector: Dict[str, Dict[str, int]] = {}
    for sector in SECTORS:
        sector_schemes = [s for s in schemes if s.sector == sector.id]
        status_counts = Counter(s.lifecycle_status.value for s in sector_schemes)
        by_sector[sector.id] = {
            "total": len(sector_schemes),
            "target": sector.target_scheme_count,
            "draft": status_counts.get(LifecycleStatus.DRAFT.value, 0),
            "reviewed_discovery": status_counts.get(
                LifecycleStatus.REVIEWED_DISCOVERY.value, 0
            ),
            "workflow_ready": status_counts.get(LifecycleStatus.WORKFLOW_READY.value, 0),
        }

    svc_status_counts = Counter(s.lifecycle_status.value for s in services)
    return {
        "total_schemes": len(schemes),
        "target_schemes": TARGET_TOTAL_SCHEMES,
        "total_services": len(services),
        "target_services": TARGET_DISTINCT_SERVICES,
        "services_by_status": dict(svc_status_counts),
        "sectors": by_sector,
    }


def load_and_validate_directory(data_dir: Path) -> Dict[str, object]:
    """Load JSON records from a data directory and run integrity validation."""
    def _load_models(subdir: str, model_cls):
        folder = data_dir / subdir
        items = []
        if folder.is_dir():
            for path in sorted(folder.rglob("*.json")):
                raw = json.loads(path.read_text(encoding="utf-8"))
                records = raw if isinstance(raw, list) else [raw]
                for rec in records:
                    items.append(model_cls(**rec))
        return items

    schemes = _load_models("schemes", Scheme)
    services = _load_models("services", GovernmentService)
    sources = _load_models("sources", SourceRecord)
    source_versions = _load_models("source_versions", SourceVersion)
    doc_types = _load_models("document_types", DocumentType)
    doc_groups = _load_models("document_groups", DocumentGroup)
    edges = _load_models("prerequisite_edges", PrerequisiteEdge)

    counts = validate_knowledge_base_integrity(
        schemes=schemes,
        services=services,
        sources=sources,
        source_versions=source_versions,
        document_types=doc_types,
        document_groups=doc_groups,
        prerequisite_edges=edges,
    )
    coverage = build_coverage_report(schemes, services)
    return {"counts": counts, "coverage": coverage}
