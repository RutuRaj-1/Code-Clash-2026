"""Regression tests for the Agriculture & Rural knowledge base (Prompt 11)."""

import json
from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_agriculture_rural_kb_meets_50_scheme_and_20_service_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] >= 300
    assert counts["services"] >= 60
    assert counts["sources"] >= 360

    for sec in (
        "social_welfare",
        "energy_ev",
        "finance_banking",
        "education",
        "women_empowerment",
    ):
        assert coverage["sectors"][sec]["total"] == 50

    ag = coverage["sectors"]["agriculture_rural"]
    assert ag["total"] == 50
    assert ag["draft"] == 50
    assert ag["reviewed_discovery"] == 0
    assert ag["workflow_ready"] == 0

    ag_schemes = json.loads(
        (DATA_DIR / "schemes" / "agriculture_rural.json").read_text(encoding="utf-8")
    )
    by_id = {s["scheme_id"]: s for s in ag_schemes}
    assert by_id["sch_ag_pm_kisan"]["rule_group_id"] == "rule_pm_kisan_elig"
    assert len(by_id["sch_ag_pm_kisan"]["application_steps"]) == 2
    assert by_id["sch_ag_rwbcis_pmfby"]["rule_group_id"] == "rule_rwbcis_pmfby_elig"
    assert len(by_id["sch_ag_rwbcis_pmfby"]["application_steps"]) == 2
