"""Regression tests for Healthcare KB and consolidated 7-sector totals (Prompt 12)."""

import json
from pathlib import Path

from app.domain.taxonomy import SECTORS
from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_healthcare_kb_and_consolidated_350_scheme_totals() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] == 350
    assert counts["services"] >= 80
    assert counts["sources"] >= 430

    for sector in SECTORS:
        sec_cov = coverage["sectors"][sector.id]
        assert sec_cov["total"] == 50
        assert sec_cov["draft"] == 50
        assert sec_cov["reviewed_discovery"] == 0
        assert sec_cov["workflow_ready"] == 0

    hc_schemes = json.loads(
        (DATA_DIR / "schemes" / "healthcare_insurance.json").read_text(encoding="utf-8")
    )
    by_id = {s["scheme_id"]: s for s in hc_schemes}
    assert by_id["sch_hc_pmjay"]["rule_group_id"] == "rule_hc_pmjay_elig"
    assert len(by_id["sch_hc_pmjay"]["application_steps"]) == 2
    assert by_id["sch_hc_mh_cmrf"]["rule_group_id"] == "rule_hc_mh_cmrf_elig"
    assert len(by_id["sch_hc_mh_cmrf"]["application_steps"]) == 2

    summary = json.loads(
        (DATA_DIR / "reports" / "catalogue_summary.json").read_text(encoding="utf-8")
    )
    assert summary["total_schemes"] == 350
    assert summary["total_services"] == 80
    assert summary["workflow_bundles_total"] == 14
