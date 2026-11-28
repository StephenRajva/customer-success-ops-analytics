import pandas as pd
import pytest

from csops.triage import SLA_HOURS, escalations, evaluate_sla, priority, train_category_model

NOW = pd.Timestamp("2026-11-27 12:00")


@pytest.mark.parametrize("impact,urgency,expected", [
    (1, 1, "P1"), (1, 2, "P2"), (2, 1, "P2"), (2, 2, "P3"), (1, 3, "P3"), (3, 1, "P3"), (2, 3, "P4"), (3, 3, "P4"),
])
def test_priority_matrix(impact, urgency, expected):
    assert priority(impact, urgency) == expected


def test_priority_rejects_bad_values():
    with pytest.raises(ValueError):
        priority(0, 2)


def _tickets():
    return pd.DataFrame({
        "ticket_id": ["T1", "T2", "T3"], "account_id": ["A", "A", "B"],
        "created_at": ["2026-11-27 00:00", "2026-11-26 00:00", "2026-11-20 00:00"],
        "resolved_at": [None, "2026-11-26 10:00", None],
        "impact": [1, 1, 3], "urgency": [1, 2, 3], "first_response_h": [0.5, 3.0, 2.0],
        "status": ["Open", "Resolved", "Open"], "description": ["x"] * 3, "category": ["c"] * 3,
    })


def test_sla_breaches():
    t = evaluate_sla(_tickets(), NOW).set_index("ticket_id")
    # T1: P1 open for 12 h (> 8 h resolution target), responded in 0.5 h (< 1 h)
    assert t.loc["T1", "priority"] == "P1"
    assert not t.loc["T1", "response_breach"] and t.loc["T1", "resolution_breach"]
    # T2: P2 responded in 3 h (> 2 h) but resolved in 10 h (< 24 h)
    assert t.loc["T2", "response_breach"] and not t.loc["T2", "resolution_breach"]
    # T3: P4 open 7.5 days = 180 h (> 120 h)
    assert t.loc["T3", "resolution_breach"]
    assert SLA_HOURS["P4"] == (8, 120)


def test_escalation_rules():
    t = evaluate_sla(_tickets(), NOW)
    e = escalations(t, NOW, burst=2)
    reasons = set(e["reason"])
    assert "Open P1 ticket" in reasons                      # T1
    assert "Open P4 ticket past SLA" in reasons             # T3
    assert any("P1/P2 tickets in 14 days" in r for r in reasons)  # account A had 2 P1/P2


def test_classifier_generalises_to_new_wording():
    from pathlib import Path
    tickets = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "sample" / "tickets.csv")
    model, metrics = train_category_model(tickets)
    assert metrics["accuracy"] > 0.9
    new = {
        "rep cannot log in, password reset did not work": "Login & access",
        "orders from yesterday still not syncing from the app": "Data sync",
        "sales report for my territory shows zero": "Reports & dashboards",
        "SAP price list import is failing": "Integration",
    }
    hits = sum(model.predict([k])[0] == v for k, v in new.items())
    assert hits >= 3   # unseen phrasings: most should still land in the right queue
