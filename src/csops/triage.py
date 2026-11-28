"""Service-desk triage: ITIL-style priority matrix, SLA evaluation, escalation rules and ticket categorisation."""
from __future__ import annotations

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

# SLA targets in hours: (first response, resolution)
SLA_HOURS = {"P1": (1, 8), "P2": (2, 24), "P3": (4, 72), "P4": (8, 120)}


def priority(impact: int, urgency: int) -> str:
    """Impact and urgency on a 1 (high) to 3 (low) scale -> P1..P4."""
    if impact not in (1, 2, 3) or urgency not in (1, 2, 3):
        raise ValueError("impact and urgency must be 1, 2 or 3")
    return {2: "P1", 3: "P2", 4: "P3"}.get(impact + urgency, "P4")


def evaluate_sla(tickets: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """Add priority, SLA targets, age/resolution hours and breach flags."""
    t = tickets.copy()
    t["created_at"] = pd.to_datetime(t["created_at"])
    t["resolved_at"] = pd.to_datetime(t["resolved_at"])
    t["priority"] = [priority(i, u) for i, u in zip(t["impact"], t["urgency"])]
    t["response_target_h"] = t["priority"].map(lambda p: SLA_HOURS[p][0])
    t["resolution_target_h"] = t["priority"].map(lambda p: SLA_HOURS[p][1])
    end = t["resolved_at"].fillna(now)
    t["elapsed_h"] = (end - t["created_at"]).dt.total_seconds() / 3600
    t["response_breach"] = t["first_response_h"] > t["response_target_h"]
    t["resolution_breach"] = t["elapsed_h"] > t["resolution_target_h"]  # open tickets past target count as breached
    t["sla_breach"] = t["response_breach"] | t["resolution_breach"]
    return t


def escalations(t: pd.DataFrame, now: pd.Timestamp, window_days: int = 14, burst: int = 3) -> pd.DataFrame:
    """Return tickets/accounts that need escalation, with the reason.

    Rules: (1) every open P1 goes to the support lead; (2) an open ticket that has breached SLA goes to the
    support lead; (3) an account with >= `burst` P1/P2 tickets in the last `window_days` goes to its CSM.
    """
    rows = []
    open_t = t[t["status"] == "Open"]
    for r in open_t.itertuples():
        if r.priority == "P1":
            rows.append({"level": "Support lead", "account_id": r.account_id, "ticket_id": r.ticket_id, "reason": "Open P1 ticket"})
        elif r.sla_breach:
            rows.append({"level": "Support lead", "account_id": r.account_id, "ticket_id": r.ticket_id,
                         "reason": f"Open {r.priority} ticket past SLA"})
    recent = t[(t["created_at"] >= now - pd.Timedelta(days=window_days)) & t["priority"].isin(["P1", "P2"])]
    for acc, n in recent.groupby("account_id").size().items():
        if n >= burst:
            rows.append({"level": "Customer success manager", "account_id": acc, "ticket_id": "",
                         "reason": f"{n} P1/P2 tickets in {window_days} days"})
    return pd.DataFrame(rows, columns=["level", "account_id", "ticket_id", "reason"])


def build_classifier() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")),
        ("clf", LogisticRegression(max_iter=1000)),
    ])


def train_category_model(tickets: pd.DataFrame, seed: int = 0) -> tuple[Pipeline, dict]:
    """Train a ticket-category classifier on description text and report held-out accuracy."""
    x_tr, x_te, y_tr, y_te = train_test_split(tickets["description"], tickets["category"], test_size=0.25,
                                              random_state=seed, stratify=tickets["category"])
    model = build_classifier().fit(x_tr, y_tr)
    pred = model.predict(x_te)
    return model, {"accuracy": accuracy_score(y_te, pred), "n_test": len(y_te),
                   "report": classification_report(y_te, pred, zero_division=0)}
