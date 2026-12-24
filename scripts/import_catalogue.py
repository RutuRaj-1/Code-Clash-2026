"""CLI for dry-run catalogue import and sector/service coverage reporting."""

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.pipeline import load_and_validate_directory  # noqa: E402
from app.schemas.integrity import IntegrityValidationError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Dry-run import & coverage report for JANSETU AI 2.0.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="Root data directory")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Validate without DB writes")
    parser.add_argument("--report-coverage", action="store_true", help="Print sector-wise coverage summary")
    args = parser.parse_args()

    try:
        result = load_and_validate_directory(args.data_dir)
    except IntegrityValidationError as exc:
        print(f"IMPORT DRY-RUN FAILED: {exc}", file=sys.stderr)
        return 1

    output = {
        "mode": "dry_run" if args.dry_run else "execute_not_enabled_in_prompt_04",
        "counts": result["counts"],
    }
    if args.report_coverage:
        output["coverage"] = result["coverage"]

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
