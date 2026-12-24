"""CLI for schema, deduplication, and referential integrity validation."""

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
    parser = argparse.ArgumentParser(description="Validate JANSETU AI 2.0 knowledge base directory.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="Root data directory")
    args = parser.parse_args()

    try:
        result = load_and_validate_directory(args.data_dir)
    except IntegrityValidationError as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
