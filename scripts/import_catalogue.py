"""CLI for governed catalogue import, freshness checks, and coverage statistics."""

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.pipeline import load_and_validate_directory  # noqa: E402
from app.repositories.boundary import AccessContext  # noqa: E402
from app.repositories.firestore_repo import FirestoreRepository  # noqa: E402
from app.schemas.catalogue import (  # noqa: E402
    GovernmentService,
    Scheme,
    SourceRecord,
    SourceVersion,
)
from app.schemas.documents import (  # noqa: E402
    DocumentGroup,
    DocumentType,
    PrerequisiteEdge,
)
from app.schemas.integrity import IntegrityValidationError  # noqa: E402
from app.schemas.publication import CatalogueBundle  # noqa: E402
from app.services.catalogue_reader import PublicCatalogueService  # noqa: E402
from app.services.publication import CataloguePublicationService  # noqa: E402


def _load_bundle(data_dir: Path) -> CatalogueBundle:
    def _load(subdir: str, model_cls):
        folder = data_dir / subdir
        items = []
        if folder.is_dir():
            for path in sorted(folder.rglob("*.json")):
                raw = json.loads(path.read_text(encoding="utf-8"))
                records = raw if isinstance(raw, list) else [raw]
                for rec in records:
                    items.append(model_cls(**rec))
        return items

    return CatalogueBundle(
        schemes=_load("schemes", Scheme),
        services=_load("services", GovernmentService),
        sources=_load("sources", SourceRecord),
        source_versions=_load("source_versions", SourceVersion),
        document_types=_load("document_types", DocumentType),
        document_groups=_load("document_groups", DocumentGroup),
        prerequisite_edges=_load("prerequisite_edges", PrerequisiteEdge),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Governed import, freshness check, and stats for JANSETU AI 2.0."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="Root data directory")
    parser.add_argument("--dry-run", action="store_true", help="Validate without Firestore writes")
    parser.add_argument("--execute", action="store_true", help="Execute transactional DRAFT import")
    parser.add_argument("--batch-id", type=str, default="cli_batch_default", help="Idempotency batch ID")
    parser.add_argument("--check-freshness", action="store_true", help="Run freshness check in Firestore")
    parser.add_argument("--stats", action="store_true", help="Query Firestore catalogue statistics")
    parser.add_argument("--report-coverage", action="store_true", help="Print local sector coverage")
    args = parser.parse_args()

    try:
        local_result = load_and_validate_directory(args.data_dir)
    except IntegrityValidationError as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    output: dict = {
        "mode": "execute" if args.execute and not args.dry_run else "dry_run",
        "counts": local_result["counts"],
    }
    if args.report_coverage:
        output["coverage"] = local_result["coverage"]

    if args.execute or args.check_freshness or args.stats:
        repo = FirestoreRepository()
        ctx = AccessContext(actor_role="reviewer")
        pub_svc = CataloguePublicationService(repo)
        reader = PublicCatalogueService(repo)

        if args.execute and not args.dry_run:
            bundle = _load_bundle(args.data_dir)
            imp_res = pub_svc.import_draft_bundle(
                bundle, ctx, batch_id=args.batch_id, dry_run=False
            )
            output["import_result"] = imp_res.model_dump(mode="json")

        if args.check_freshness:
            fresh_res = pub_svc.check_freshness(ctx, dry_run=args.dry_run)
            output["freshness"] = fresh_res.model_dump(mode="json")

        if args.stats:
            output["firestore_stats"] = reader.get_catalogue_stats(ctx)

    print(json.dumps(output, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
