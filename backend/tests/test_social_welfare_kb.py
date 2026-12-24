"""Regression tests for the curated Social Welfare knowledge base (Prompt 06)."""

from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_social_welfare_kb_meets_50_scheme_and_2_workflow_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] >= 50
    assert counts["services"] >= 4
    assert counts["sources"] >= 54
    assert counts["prerequisite_edges"] >= 6

    sw = coverage["sectors"]["social_welfare"]
    assert sw["total"] == 50
    assert sw["draft"] == 50
    assert sw["reviewed_discovery"] == 0
    assert sw["workflow_ready"] == 0
