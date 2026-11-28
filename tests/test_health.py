import pandas as pd
import pytest

from csops.health import WEIGHTS, component_scores, health_score, playbook, rag, renewal_risk


def test_weights_sum_to_one():
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)


def test_component_scores_bounds_and_values():
    c = component_scores(adoption=0.8, trend=0.0, high_pri_per_100=0, sla_ok_rate=1.0, csat_mean=5)
    assert c == {"adoption": 100.0, "trend": 50.0, "support": 100.0, "sla": 100.0, "csat": 100.0}
    assert health_score(c) == pytest.approx(100 - 0.15 * 50)
    low = component_scores(0.0, -1.0, 10, 0.0, 1)
    assert all(v == 0 for v in low.values())


def test_rag_thresholds():
    assert (rag(70), rag(69.9), rag(50), rag(49.9)) == ("Green", "Amber", "Amber", "Red")


def test_renewal_risk():
    assert renewal_risk("Red", 30) == "Critical"
    assert renewal_risk("Red", 200) == "At risk"
    assert renewal_risk("Amber", 60) == "At risk"
    assert renewal_risk("Amber", 200) == "Healthy"
    assert renewal_risk("Green", 10) == "Healthy"


def test_playbook_triggers():
    row = {"adoption": 0.3, "trend": -0.1, "high_pri_per_100": 3, "sla_ok_rate": 0.7, "csat_mean": 2.5,
           "days_to_renewal": 45, "status": "Red"}
    assert len(playbook(row)) == 6
    healthy = {"adoption": 0.9, "trend": 0.05, "high_pri_per_100": 0, "sla_ok_rate": 0.95, "csat_mean": 4.6,
               "days_to_renewal": 200, "status": "Green"}
    assert playbook(healthy)[0].startswith("Keep the regular cadence")


def test_end_to_end_report(tmp_path):
    from pathlib import Path
    from csops.report import run
    out = run(Path(__file__).resolve().parents[1] / "data" / "sample", tmp_path)
    assert (tmp_path / "summary.md").exists()
    assert len(out["health"]) == 40
    assert set(out["health"]["status"]) <= {"Green", "Amber", "Red"}
