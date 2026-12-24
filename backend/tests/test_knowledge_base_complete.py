"""Consolidated Knowledge Base audit tests (Prompt 13: 350 schemes, 100 services, 14 workflows)."""

import json
from pathlib import Path

from app.domain.taxonomy import SECTORS
from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_complete_knowledge_base_350_schemes_100_services_14_workflows() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] == 350
    assert counts["services"] == 100
    assert counts["sources"] == 450
    assert counts["source_versions"] == 450

    for sector in SECTORS:
        assert coverage["sectors"][sector.id]["total"] == 50
        assert coverage["sectors"][sector.id]["draft"] == 50

    audit = json.loads((DATA_DIR / "reports" / "kb_audit.json").read_text(encoding="utf-8"))
    assert audit["workflow_bundles_audited"] == 14
    assert audit["cycles_detected"] == 0
    assert audit["duplicates_detected"] == 0
    assert audit["referential_integrity_passed"] is True
