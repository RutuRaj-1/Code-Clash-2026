"""Regression tests for the Finance & Banking knowledge base (Prompt 08)."""

import json
from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_finance_banking_kb_meets_50_scheme_and_2_workflow_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] >= 150
    assert counts["services"] >= 12
    assert counts["sources"] >= 162

    assert coverage["sectors"]["social_welfare"]["total"] == 50
    assert coverage["sectors"]["energy_ev"]["total"] == 50

    fb = coverage["sectors"]["finance_banking"]
    assert fb["total"] == 50
    assert fb["draft"] == 50
    assert fb["reviewed_discovery"] == 0
    assert fb["workflow_ready"] == 0

    fb_schemes = json.loads(
        (DATA_DIR / "schemes" / "finance_banking.json").read_text(encoding="utf-8")
    )
    by_id = {s["scheme_id"]: s for s in fb_schemes}
    assert by_id["sch_fb_pm_jan_dhan"]["rule_group_id"] == "rule_pm_jan_dhan_elig"
    assert len(by_id["sch_fb_pm_jan_dhan"]["application_steps"]) == 2
    assert by_id["sch_fb_pm_mudra"]["rule_group_id"] == "rule_pm_mudra_elig"
    assert len(by_id["sch_fb_pm_mudra"]["application_steps"]) == 2
