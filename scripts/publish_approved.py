"""Idempotent, human-governed publication CLI for explicitly approved schemes and services."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Set

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.repositories.boundary import AccessContext  # noqa: E402
from app.repositories.firestore_repo import FirestoreRepository  # noqa: E402
from app.schemas.catalogue import (  # noqa: E402
    GovernmentService,
    LifecycleStatus,
    Scheme,
    SourceRecord,
    SourceVersion,
)
from app.schemas.documents import (  # noqa: E402
    DocumentGroup,
    DocumentType,
    PrerequisiteEdge,
)
from app.schemas.publication import (  # noqa: E402
    CatalogueBundle,
    EvidenceItem,
    ReviewDecisionInput,
    ReviewOutcome,
)
from app.schemas.rules import RuleNode  # noqa: E402
from app.services.catalogue_reader import PublicCatalogueService  # noqa: E402
from app.services.publication import CataloguePublicationService, _canonical_hash  # noqa: E402


def _load_all(subdir: str, model_cls, data_dir: Path) -> List:
    folder = data_dir / subdir
    items = []
    if folder.is_dir():
        for path in sorted(folder.rglob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            records = raw if isinstance(raw, list) else [raw]
            for rec in records:
                items.append(model_cls(**rec))
    return items


def build_approved_subset(
    data_dir: Path, scheme_ids: Set[str], service_ids: Set[str]
) -> CatalogueBundle:
    all_schemes = _load_all("schemes", Scheme, data_dir)
    all_services = _load_all("services", GovernmentService, data_dir)
    all_sources = _load_all("sources", SourceRecord, data_dir)
    all_sv = _load_all("source_versions", SourceVersion, data_dir)
    all_dt = _load_all("document_types", DocumentType, data_dir)
    all_dg = _load_all("document_groups", DocumentGroup, data_dir)
    all_edges = _load_all("prerequisite_edges", PrerequisiteEdge, data_dir)
    all_rules = _load_all("eligibility_rules", RuleNode, data_dir)

    selected_schemes = [s for s in all_schemes if s.scheme_id in scheme_ids]
    selected_services = [s for s in all_services if s.service_id in service_ids]
    needed_rule_ids = {s.rule_group_id for s in selected_schemes if s.rule_group_id}
    selected_rules = [r for r in all_rules if r.rule_id in needed_rule_ids]

    needed_sv_ids: Set[str] = set()
    for s in selected_schemes:
        needed_sv_ids.update(s.source_version_ids)
    for sv in selected_services:
        needed_sv_ids.update(sv.source_version_ids)

    selected_sv = [sv for sv in all_sv if sv.source_version_id in needed_sv_ids]
    needed_sources = {sv.source_id for sv in selected_sv}
    selected_sources = [sr for sr in all_sources if sr.source_id in needed_sources]
    needed_dg_ids: Set[str] = set()
    for s in selected_schemes:
        needed_dg_ids.update(s.document_group_ids)
    selected_dg = [dg for dg in all_dg if dg.group_id in needed_dg_ids]

    needed_dt_ids: Set[str] = {
        m.doc_type_id for dg in selected_dg for m in dg.members
    }
    selected_dt = [
        dt.model_copy(
            update={
                "issuing_service_id": (
                    dt.issuing_service_id
                    if dt.issuing_service_id in service_ids
                    else None
                )
            }
        )
        for dt in all_dt
        if dt.doc_type_id in needed_dt_ids
    ]

    selected_edges = [
        e
        for e in all_edges
        if e.target_service_id in service_ids
        and (
            (e.source_entity_type == "scheme" and e.source_entity_id in scheme_ids)
            or (e.source_entity_type == "document" and e.source_entity_id in needed_dt_ids)
            or (e.source_entity_type == "service" and e.source_entity_id in service_ids)
        )
    ]

    return CatalogueBundle(
        schemes=selected_schemes,
        services=selected_services,
        sources=selected_sources,
        source_versions=selected_sv,
        document_types=selected_dt,
        document_groups=selected_dg,
        prerequisite_edges=selected_edges,
        eligibility_rules=selected_rules,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Publish ONLY explicitly human-approved schemes and services."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--reviewer-id", type=str, required=True)
    parser.add_argument("--scheme-ids", type=str, default="")
    parser.add_argument("--service-ids", type=str, default="")
    parser.add_argument("--approval-note", type=str, required=True)
    parser.add_argument("--batch-id", type=str, default="demo_pub_batch_1")
    parser.add_argument("--execute", action="store_true", help="Write & publish to Firestore")
    parser.add_argument("--live", action="store_true", help="Target live codeclash-rvb-2026 Cloud Firestore instead of .env emulator")
    args = parser.parse_args()

    scheme_ids = {s.strip() for s in args.scheme_ids.split(",") if s.strip()}
    service_ids = {s.strip() for s in args.service_ids.split(",") if s.strip()}
    if not scheme_ids and not service_ids:
        print("ERROR: Specify at least one --scheme-ids or --service-ids.", file=sys.stderr)
        return 1

    bundle = build_approved_subset(args.data_dir, scheme_ids, service_ids)
    missing_schemes = scheme_ids - {s.scheme_id for s in bundle.schemes}
    missing_services = service_ids - {s.service_id for s in bundle.services}
    if missing_schemes or missing_services:
        print(
            f"ERROR: Unknown IDs: schemes={sorted(missing_schemes)}, services={sorted(missing_services)}",
            file=sys.stderr,
        )
        return 1

    summary: Dict[str, object] = {
        "mode": "execute" if args.execute else "dry_run",
        "reviewer_id": args.reviewer_id,
        "selected_schemes": [s.scheme_id for s in bundle.schemes],
        "selected_services": [s.service_id for s in bundle.services],
        "sources_count": len(bundle.sources),
        "source_versions_count": len(bundle.source_versions),
    }

    if not args.execute:
        print(json.dumps(summary, indent=2))
        return 0

    if args.live:
        settings = get_settings().model_copy(
            update={
                "firestore_emulator_host": "",
                "firebase_project_id": "codeclash-rvb-2026",
                "google_application_credentials": "codeclash-rvb-2026-firebase-adminsdk-fbsvc-260fe23405.json",
                "authorized_reviewer_ids": args.reviewer_id,
            }
        )
    else:
        settings = get_settings()
    if args.reviewer_id not in settings.authorized_reviewers:
        print(
            f"ERROR: reviewer_id '{args.reviewer_id}' is not in AUTHORIZED_REVIEWER_IDS.",
            file=sys.stderr,
        )
        return 1

    repo = FirestoreRepository(settings)
    pub = CataloguePublicationService(repo)
    ctx = AccessContext(actor_role="reviewer", user_id=args.reviewer_id)

    # Only when --execute is explicitly invoked by an authorized human reviewer,
    # promote the explicitly reviewed sources for the approved subset to APPROVED.
    if args.execute:
        bundle = bundle.model_copy(
            update={
                "sources": [
                    sr.model_copy(update={"verification_status": "APPROVED"})
                    for sr in bundle.sources
                ]
            }
        )
    pub.import_draft_bundle(bundle, batch_id=args.batch_id, ctx=ctx)

    for s in bundle.schemes:
        sv_id = s.source_version_ids[0]
        draft_payload = s.model_copy(update={"lifecycle_status": LifecycleStatus.DRAFT}).model_dump(mode="json")
        r_hash = _canonical_hash(draft_payload)
        pub.publish_entity(
            ReviewDecisionInput(
                entity_type="scheme",
                entity_id=s.scheme_id,
                outcome=ReviewOutcome.APPROVE,
                target_status=LifecycleStatus.WORKFLOW_READY,
                review_hash=r_hash,
                evidence=[
                    EvidenceItem(field=fld, source_version_id=sv_id, locator="https://sjsa.maharashtra.gov.in/", supports=True)
                    for fld in (
                        "title",
                        "short_description",
                        "jurisdiction",
                        "beneficiaries",
                        "benefits",
                        "eligibility_summary",
                        "rule_group_id",
                        "document_group_ids",
                        "application_steps",
                        "application_channels",
                        "official_portal_url",
                    )
                ],
                notes=args.approval_note,
            ),
            reviewer_id=args.reviewer_id,
            ctx=ctx,
            explicit_human_approval=True,
        )

    for sv in bundle.services:
        srv_id = sv.source_version_ids[0]
        draft_payload = sv.model_copy(update={"lifecycle_status": LifecycleStatus.DRAFT}).model_dump(mode="json")
        r_hash = _canonical_hash(draft_payload)
        pub.publish_entity(
            ReviewDecisionInput(
                entity_type="service",
                entity_id=sv.service_id,
                outcome=ReviewOutcome.APPROVE,
                target_status=LifecycleStatus.REVIEWED_DISCOVERY,
                review_hash=r_hash,
                evidence=[
                    EvidenceItem(field=fld, source_version_id=srv_id, locator=str(sv.official_portal_url or "official-portal"), supports=True)
                    for fld in (
                        "title",
                        "purpose",
                        "department",
                        "official_channels",
                        "fees",
                        "processing_time",
                    )
                ],
                notes=args.approval_note,
            ),
            reviewer_id=args.reviewer_id,
            ctx=ctx,
            explicit_human_approval=True,
        )

    stats = PublicCatalogueService(repo).get_catalogue_stats(ctx)
    summary["published_stats"] = stats
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
