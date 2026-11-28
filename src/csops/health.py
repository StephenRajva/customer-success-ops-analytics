"""Customer health score, RAG status, renewal risk and playbook actions."""
from __future__ import annotations

import numpy as np
import pandas as pd

WEIGHTS = {"adoption": 0.35, "trend": 0.15, "support": 0.15, "sla": 0.10, "csat": 0.25}


def component_scores(adoption: float, trend: float, high_pri_per_100: float, sla_ok_rate: float, csat_mean: float) -> dict:
    """Each component on 0-100.

    adoption           active users / licensed seats; 80% or more earns full marks
    trend              relative change in active users (last 4 weeks vs previous 4); -20% -> 0, +20% -> 100
    high_pri_per_100   P1/P2 tickets in the last 30 days per 100 licensed seats; each one costs 25 points
    sla_ok_rate        share of the account's tickets without an SLA breach
    csat_mean          average CSAT on a 1-5 scale
    """
    return {
        "adoption": float(np.clip(adoption / 0.8, 0, 1) * 100),
        "trend": float(np.clip(50 + trend * 250, 0, 100)),
        "support": float(np.clip(100 - 25 * high_pri_per_100, 0, 100)),
        "sla": float(np.clip(sla_ok_rate, 0, 1) * 100),
        "csat": float(np.clip((csat_mean - 1) / 4, 0, 1) * 100),
    }


def health_score(components: dict) -> float:
    return sum(WEIGHTS[k] * components[k] for k in WEIGHTS)


def rag(score: float) -> str:
    return "Green" if score >= 70 else "Amber" if score >= 50 else "Red"


def renewal_risk(status: str, days_to_renewal: int) -> str:
    if status == "Red" and days_to_renewal <= 90:
        return "Critical"
    if status == "Red" or (status == "Amber" and days_to_renewal <= 90):
        return "At risk"
    return "Healthy"


def playbook(row: dict) -> list[str]:
    """Next-best actions for a CSM, from the raw signals."""
    acts = []
    if row["adoption"] < 0.5:
        acts.append("Run a refresher training for field reps and chase inactive users with their managers")
    if row["trend"] < -0.05:
        acts.append("Usage is falling: book a check-in with the customer's sales-ops head")
    if row["high_pri_per_100"] >= 2:
        acts.append("Review the top ticket categories and raise a root-cause item with product/support")
    if row["sla_ok_rate"] < 0.8:
        acts.append("Escalate SLA misses to the support lead and agree a recovery plan")
    if row["csat_mean"] < 3:
        acts.append("Call the executive sponsor to collect feedback before it reaches the renewal")
    if row["days_to_renewal"] <= 90 and row["status"] != "Green":
        acts.append("Prepare a renewal success plan and schedule a business review (QBR)")
    return acts or ["Keep the regular cadence; look for expansion (more seats/modules)"]


def score_accounts(accounts: pd.DataFrame, usage: pd.DataFrame, tickets_sla: pd.DataFrame, csat: pd.DataFrame,
                   now: pd.Timestamp) -> pd.DataFrame:
    usage = usage.copy()
    usage["week_start"] = pd.to_datetime(usage["week_start"])
    rows = []
    for a in accounts.itertuples():
        u = usage[usage["account_id"] == a.account_id].sort_values("week_start")
        last4, prev4 = u["active_users"].iloc[-4:].mean(), u["active_users"].iloc[-8:-4].mean()
        adoption = last4 / a.licensed_seats
        trend = (last4 - prev4) / prev4 if prev4 else 0.0
        t = tickets_sla[tickets_sla["account_id"] == a.account_id]
        recent_hp = t[(t["created_at"] >= now - pd.Timedelta(days=30)) & t["priority"].isin(["P1", "P2"])]
        hp100 = len(recent_hp) / a.licensed_seats * 100
        sla_ok = 1 - t["sla_breach"].mean() if len(t) else 1.0
        cs = csat.loc[csat["account_id"] == a.account_id, "score"]
        csat_mean = cs.mean() if len(cs) else 3.0
        comp = component_scores(adoption, trend, hp100, sla_ok, csat_mean)
        score = health_score(comp)
        days = (pd.Timestamp(a.renewal_date) - now).days
        status = rag(score)
        row = {"account_id": a.account_id, "account_name": a.account_name, "vertical": a.vertical,
               "licensed_seats": a.licensed_seats, "arr_inr_lakh": a.arr_inr_lakh, "adoption": adoption,
               "trend": trend, "high_pri_per_100": hp100, "sla_ok_rate": sla_ok, "csat_mean": csat_mean,
               **{f"score_{k}": v for k, v in comp.items()}, "health_score": score, "status": status,
               "days_to_renewal": days, "renewal_risk": renewal_risk(status, days)}
        row["actions"] = " | ".join(playbook(row))
        rows.append(row)
    return pd.DataFrame(rows).sort_values("health_score").reset_index(drop=True)
