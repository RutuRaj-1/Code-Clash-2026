"""Referential integrity, deduplication, and capacity validation for the knowledge base."""

from collections import Counter
from typing import AbstractSet, Dict, Iterable, List, Mapping, Optional

from app.domain.taxonomy import (
    SECTORS,
    TARGET_DISTINCT_SERVICES,
    TARGET_TOTAL_SCHEMES,
)
from app.schemas.catalogue import (
    GovernmentService,
    LifecycleStatus,
    Scheme,
    SourceRecord,
    SourceVerificationStatus,
    SourceVersion,
)
from app.schemas.documents import DocumentGroup, DocumentType, PrerequisiteEdge


class IntegrityValidationError(ValueError):
    """Raised when catalogue records violate uniqueness, capacity, or referential integrity."""


def validate_knowledge_base_integrity(
    *,
    schemes: Iterable[Scheme],
    services: Iterable[GovernmentService],
    sources: Iterable[SourceRecord],
    source_versions: Iterable[SourceVersion],
    document_types: Iterable[DocumentType],
    document_groups: Iterable[DocumentGroup],
    prerequisite_edges: Iterable[PrerequisiteEdge],
    known_external_ids: Optional[Mapping[str, AbstractSet[str]]] = None,
) -> Dict[str, int]:
    """Validate unique IDs, slug dedup, sector/service capacity, and foreign-key refs.

    known_external_ids maps collection names to IDs already persisted elsewhere, so an
    incremental batch may reference them without repeating the records.
    """
    external = known_external_ids or {}
    scheme_list = list(schemes)
    service_list = list(services)
    source_list = list(sources)
    sv_list = list(source_versions)
    dt_list = list(document_types)
    dg_list = list(document_groups)
    edge_list = list(prerequisite_edges)

    errors: List[str] = []

    def _check_unique(items: Iterable[object], attr: str, label: str) -> set[str]:
        seen: set[str] = set()
        for item in items:
            val = getattr(item, attr)
            if val in seen:
                errors.append(f"Duplicate {label}: '{val}'.")
            seen.add(val)
        return seen

    scheme_ids = _check_unique(scheme_list, "scheme_id", "scheme_id")
    _check_unique(scheme_list, "canonical_slug", "scheme canonical_slug")
    service_ids = _check_unique(service_list, "service_id", "service_id")
    _check_unique(service_list, "canonical_slug", "service canonical_slug")
    source_ids = _check_unique(source_list, "source_id", "source_id")
    sv_map: Dict[str, SourceVersion] = {}
    for sv in sv_list:
        if sv.source_version_id in sv_map:
            errors.append(f"Duplicate source_version_id: '{sv.source_version_id}'.")
        sv_map[sv.source_version_id] = sv
        if sv.source_id not in source_ids | external.get("sources", set()):
            errors.append(
                f"SourceVersion '{sv.source_version_id}' references unknown source_id '{sv.source_id}'."
            )

    dt_ids = _check_unique(dt_list, "doc_type_id", "doc_type_id")
    dg_ids = _check_unique(dg_list, "group_id", "document group_id")
    _check_unique(edge_list, "edge_id", "prerequisite edge_id")

    scheme_ids |= external.get("schemes", set())
    service_ids |= external.get("services", set())
    dt_ids |= external.get("document_types", set())
    dg_ids |= external.get("document_groups", set())
    external_sv_ids = external.get("source_versions", set())

    # Capacity checks (350 schemes across 7 sectors @ 50/sector; 100 distinct services)
    if len(scheme_list) > TARGET_TOTAL_SCHEMES:
        errors.append(
            f"Scheme count {len(scheme_list)} exceeds target capacity {TARGET_TOTAL_SCHEMES}."
        )
    sector_limits = {s.id: s.target_scheme_count for s in SECTORS}
    sector_counts = Counter(s.sector for s in scheme_list)
    for sector_id, count in sector_counts.items():
        if count > sector_limits.get(sector_id, 0):
            errors.append(
                f"Sector '{sector_id}' count {count} exceeds limit {sector_limits.get(sector_id, 0)}."
            )

    if len(service_list) > TARGET_DISTINCT_SERVICES:
        errors.append(
            f"Service count {len(service_list)} exceeds target capacity {TARGET_DISTINCT_SERVICES}."
        )

    source_by_id = {s.source_id: s for s in source_list}
    published_states = {LifecycleStatus.REVIEWED_DISCOVERY, LifecycleStatus.WORKFLOW_READY}

    # Referential checks for schemes
    for scheme in scheme_list:
        for sv_id in scheme.source_version_ids:
            sv = sv_map.get(sv_id)
            if sv is None:
                if sv_id in external_sv_ids:
                    continue
                errors.append(f"Scheme '{scheme.scheme_id}' references missing source_version_id '{sv_id}'.")
            elif scheme.lifecycle_status in published_states:
                parent_source = source_by_id.get(sv.source_id)
                if parent_source and parent_source.verification_status != SourceVerificationStatus.APPROVED:
                    errors.append(
                        f"Published scheme '{scheme.scheme_id}' cannot use unapproved source '{sv.source_id}'."
                    )
        for dg_id in scheme.document_group_ids:
            if dg_id not in dg_ids:
                errors.append(f"Scheme '{scheme.scheme_id}' references missing document_group_id '{dg_id}'.")

    # Referential checks for services
    for service in service_list:
        for sv_id in service.source_version_ids:
            sv = sv_map.get(sv_id)
            if sv is None:
                if sv_id in external_sv_ids:
                    continue
                errors.append(f"Service '{service.service_id}' references missing source_version_id '{sv_id}'.")
            elif service.lifecycle_status in published_states:
                parent_source = source_by_id.get(sv.source_id)
                if parent_source and parent_source.verification_status != SourceVerificationStatus.APPROVED:
                    errors.append(
                        f"Published service '{service.service_id}' cannot use unapproved source '{sv.source_id}'."
                    )
        for dg_id in service.required_doc_group_ids:
            if dg_id not in dg_ids:
                errors.append(f"Service '{service.service_id}' references missing document_group_id '{dg_id}'.")

    # Referential checks for document types & groups
    for dt in dt_list:
        if dt.issuing_service_id and dt.issuing_service_id not in service_ids:
            errors.append(
                f"DocumentType '{dt.doc_type_id}' references missing issuing_service_id '{dt.issuing_service_id}'."
            )
    for dg in dg_list:
        for member in dg.members:
            if member.doc_type_id not in dt_ids:
                errors.append(
                    f"DocumentGroup '{dg.group_id}' references missing doc_type_id '{member.doc_type_id}'."
                )

    # Referential checks for prerequisite edges
    for edge in edge_list:
        if edge.target_service_id not in service_ids:
            errors.append(
                f"PrerequisiteEdge '{edge.edge_id}' references missing target_service_id '{edge.target_service_id}'."
            )
        if edge.source_entity_type == "scheme" and edge.source_entity_id not in scheme_ids:
            errors.append(
                f"PrerequisiteEdge '{edge.edge_id}' references missing scheme '{edge.source_entity_id}'."
            )
        if edge.source_entity_type == "service" and edge.source_entity_id not in service_ids:
            errors.append(
                f"PrerequisiteEdge '{edge.edge_id}' references missing service '{edge.source_entity_id}'."
            )
        if edge.source_entity_type == "document" and edge.source_entity_id not in dt_ids:
            errors.append(
                f"PrerequisiteEdge '{edge.edge_id}' references missing document '{edge.source_entity_id}'."
            )
        if edge.required_doc_type_id and edge.required_doc_type_id not in dt_ids:
            errors.append(
                f"PrerequisiteEdge '{edge.edge_id}' references missing required_doc_type_id '{edge.required_doc_type_id}'."
            )

    if errors:
        raise IntegrityValidationError("; ".join(errors))

    return {
        "schemes": len(scheme_list),
        "services": len(service_list),
        "sources": len(source_list),
        "source_versions": len(sv_list),
        "document_types": len(dt_list),
        "document_groups": len(dg_list),
        "prerequisite_edges": len(edge_list),
    }
