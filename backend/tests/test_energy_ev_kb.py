"""Regression tests for the Energy & EV knowledge base (Prompt 07)."""

import json
from pathlib import Path

from app.ingestion.pipeline import load_and_validate_directory

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_energy_ev_kb_meets_50_scheme_and_2_workflow_targets() -> None:
    result = load_and_validate_directory(DATA_DIR)
    counts = result["counts"]
    coverage = result["coverage"]

    assert counts["schemes"] == 100
    assert counts["services"] == 8
    assert counts["sources"] == 108

    # Social Welfare preserved
    assert coverage["sectors"]["social_welfare"]["total"] == 50
    assert coverage["sectors"]["social_welfare"]["draft"] == 50

    # Energy & EV curated
    ev = coverage["sectors"]["energy_ev"]
    assert ev["total"] == 50
    assert ev["draft"] == 50
    assert ev["reviewed_discovery"] == 0
    assert ev["workflow_ready"] == 0

    # Verify both workflow bundles exist with deterministic rules & steps
    ev_schemes = json.loads((DATA_DIR / "schemes" / "energy_ev.json").read_text(encoding="utf-8"))
    by_id = {s["scheme_id"]: s for s in ev_schemes}
    assert by_id["sch_ev_pm_surya_ghar"]["rule_group_id"] == "rule_pm_surya_ghar_elig"
    assert len(by_id["sch_ev_pm_surya_ghar"]["application_steps"]) == 3
    assert by_id["sch_ev_pm_e_drive"]["rule_group_id"] == "rule_pm_e_drive_elig"
    assert by_id["sch_ev_pm_e_drive"]["deadline_status"] == "published"
    assert len(by_id["sch_ev_pm_e_drive"]["application_steps"]) == 3
