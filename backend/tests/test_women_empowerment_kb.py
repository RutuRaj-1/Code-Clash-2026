"""Regression tests for the Women Empowerment knowledge base (Prompt 10)."""

import json
from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_women_empowerment_kb_meets_50_scheme_and_2_workflow_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] >= 250
    assert counts["services"] >= 40
    assert counts["sources"] >= 290

    for sec in ("social_welfare", "energy_ev", "finance_banking", "education"):
        assert coverage["sectors"][sec]["total"] == 50

    we = coverage["sectors"]["women_empowerment"]
    assert we["total"] == 50
    assert we["draft"] == 50
    assert we["reviewed_discovery"] == 0
    assert we["workflow_ready"] == 0

    we_schemes = json.loads(
        (DATA_DIR / "schemes" / "women_empowerment.json").read_text(encoding="utf-8")
    )
    by_id = {s["scheme_id"]: s for s in we_schemes}
    assert by_id["sch_we_ladki_bahin"]["rule_group_id"] == "rule_ladki_bahin_elig"
    assert len(by_id["sch_we_ladki_bahin"]["application_steps"]) == 2
    assert by_id["sch_we_pmmvy"]["rule_group_id"] == "rule_pmmvy_elig"
    assert len(by_id["sch_we_pmmvy"]["application_steps"]) == 2
