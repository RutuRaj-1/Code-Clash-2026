"""CLI for controlled official source ingestion into DRAFT JSON files."""

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.manifest import SourceManifest  # noqa: E402
from app.ingestion.pipeline import run_manifest_ingestion  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest official sources into DRAFT records.")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to manifest JSON")
    parser.add_argument("--output-dir", type=Path, default=Path("data/drafts"), help="Draft output directory")
    parser.add_argument("--limit", type=int, default=None, help="Max manifest entries to process")
    parser.add_argument("--dry-run", action="store_true", help="Run without writing output files")
    args = parser.parse_args()

    manifest = SourceManifest.model_validate_json(args.manifest.read_text(encoding="utf-8"))
    report = run_manifest_ingestion(manifest, limit=args.limit)

    summary = {
        "total_manifest_entries": report.total_manifest_entries,
        "fetched_count": report.fetched_count,
        "draft_schemes": len(report.schemes),
        "draft_services": len(report.services),
        "duplicate_schemes": len(report.duplicate_scheme_ids),
        "duplicate_services": len(report.duplicate_service_ids),
        "inaccessible_sources": report.inaccessible_sources,
    }
    print(json.dumps(summary, indent=2))

    if not args.dry_run:
        # One folder per collection: the layout read by the validate and import commands.
        for collection in ("schemes", "services", "sources", "source_versions"):
            records = getattr(report, collection)
            folder = args.output_dir / collection
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{collection}.json").write_text(
                json.dumps([r.model_dump(mode="json") for r in records], indent=2),
                encoding="utf-8",
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
