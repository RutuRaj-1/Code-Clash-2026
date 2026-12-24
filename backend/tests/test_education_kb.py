"""Regression tests for the Education & Scholarships knowledge base (Prompt 09)."""

import json
from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_education_kb_meets_50_scheme_and_2_workflow_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] >= 200
    assert counts["services"] >= 30
    assert counts["sources"] >= 230

    assert coverage["sectors"]["social_welfare"]["total"] == 50
    assert coverage["sectors"]["energy_ev"]["total"] == 50
    assert coverage["sectors"]["finance_banking"]["total"] == 50

    edu = coverage["sectors"]["education"]
    assert edu["total"] == 50
    assert edu["draft"] == 50
    assert edu["reviewed_discovery"] == 0
    assert edu["workflow_ready"] == 0

    edu_schemes = json.loads((DATA_DIR / "schemes" / "education.json").read_text(encoding="utf-8"))
    by_id = {s["scheme_id"]: s for s in edu_schemes}
    assert by_id["sch_edu_mahadbt_rcsm"]["rule_group_id"] == "rule_mahadbt_rcsm_elig"
    assert len(by_id["sch_edu_mahadbt_rcsm"]["application_steps"]) == 2
    assert by_id["sch_edu_pm_usp_csss"]["rule_group_id"] == "rule_pm_usp_csss_elig"
    assert len(by_id["sch_edu_pm_usp_csss"]["application_steps"]) == 2
