"""Generate a SYNTHETIC dataset for a B2B SaaS retail-execution platform.

The model: consumer-goods brands (FMCG, agri-inputs, pharma, building materials)
license a sales-force-automation app for their field reps. We simulate
12 weeks of product usage, support tickets with free-text descriptions, and
CSAT survey responses for 40 accounts. Nothing here is real company or
customer data; every value comes from seeded random draws so results are
reproducible.

Usage:  python data/generate_sample_data.py [--out data/sample] [--seed 7]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

VERTICALS = ["FMCG", "Agri-inputs", "Pharma", "Building materials"]
REGIONS = ["India-South", "India-North", "India-West", "South Asia", "Africa"]
TODAY = pd.Timestamp("2026-11-27")

# Ticket templates per category; {x} slots add variety
TEMPLATES = {
    "Login & access": [
        "User {u} cannot log in after password reset",
        "Field rep {u} locked out of the mobile app",
        "Need access rights for new area manager {u}",
        "OTP not received for login by rep {u}",
    ],
    "Data sync": [
        "Orders captured offline by {u} not syncing to server",
        "Beat plan changes not reflecting on rep {u} device",
        "Sync stuck at {p} percent for territory {t}",
        "Duplicate outlets created after sync in territory {t}",
    ],
    "Order capture": [
        "Scheme discount not applied on order for outlet {o}",
        "Unable to add SKU to order, app crashes for {u}",
        "Order total mismatch with price list in territory {t}",
        "Rep {u} cannot submit order, button greyed out",
    ],
    "Reports & dashboards": [
        "Daily sales report shows zero for territory {t}",
        "Dashboard secondary sales numbers do not match ERP",
        "Need new report on outlet visits by region {t}",
        "Export to Excel failing for monthly report",
    ],
    "Configuration": [
        "Please add {n} new SKUs to the product master",
        "Change beat plan frequency for territory {t}",
        "Update scheme rules for festive season",
        "Create new user role for distributor salesman",
    ],
    "Integration": [
        "ERP order push failing with timeout error",
        "Distributor management system sync returned error 500",
        "Price list not imported from SAP since yesterday",
        "API token expired for invoice integration",
    ],
}
CATEGORY_IMPACT = {  # default business impact of a category (1 = high, 3 = low)
    "Login & access": 2, "Data sync": 1, "Order capture": 1,
    "Reports & dashboards": 3, "Configuration": 3, "Integration": 1,
}


def generate(out: Path, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)

    n = 40
    accounts = pd.DataFrame({
        "account_id": [f"ACC-{i:03d}" for i in range(1, n + 1)],
        "account_name": [f"Brand {chr(65 + i % 26)}{i // 26 + 1}" for i in range(n)],
        "vertical": rng.choice(VERTICALS, n),
        "region": rng.choice(REGIONS, n),
        "licensed_seats": rng.choice([50, 100, 200, 400, 800], n, p=[0.2, 0.3, 0.25, 0.15, 0.1]),
        "go_live_date": [TODAY - pd.Timedelta(days=int(d)) for d in rng.integers(60, 900, n)],
    })
    accounts["renewal_date"] = [TODAY + pd.Timedelta(days=int(d)) for d in rng.integers(10, 365, n)]
    accounts["arr_inr_lakh"] = (accounts["licensed_seats"] * rng.uniform(0.08, 0.14, n)).round(1)
    # hidden "true" engagement level drives everything else
    engagement = rng.beta(4, 2, n)
    trend = rng.normal(0, 0.012, n)  # weekly drift in adoption

    usage_rows, ticket_rows, csat_rows = [], [], []
    weeks = pd.date_range(end=TODAY, periods=12, freq="W-MON")
    tid = 0
    for i, a in accounts.iterrows():
        for w, wk in enumerate(weeks):
            rate = float(np.clip(engagement[i] + trend[i] * w + rng.normal(0, 0.03), 0.05, 1.0))
            active = int(a.licensed_seats * rate)
            usage_rows.append({
                "account_id": a.account_id, "week_start": wk.date(), "active_users": active,
                "orders_captured": int(active * rng.uniform(18, 30)),
                "visits_logged": int(active * rng.uniform(25, 40)),
            })
        # tickets: lower engagement -> more friction
        n_tickets = rng.poisson(4 + 18 * (1 - engagement[i]) * a.licensed_seats / 200)
        for _ in range(n_tickets):
            tid += 1
            cat = rng.choice(list(TEMPLATES))
            text = rng.choice(TEMPLATES[cat]).format(
                u=f"R{rng.integers(100, 999)}", t=f"T{rng.integers(1, 60)}", o=f"O{rng.integers(1000, 9999)}",
                p=rng.integers(10, 95), n=rng.integers(5, 80))
            impact = int(np.clip(CATEGORY_IMPACT[cat] + rng.choice([-1, 0, 0, 1]), 1, 3))
            urgency = int(rng.choice([1, 2, 3], p=[0.2, 0.45, 0.35]))
            created = TODAY - pd.Timedelta(hours=float(rng.uniform(1, 84 * 24)))
            prio = {2: "P1", 3: "P2", 4: "P3"}.get(impact + urgency, "P4")
            resp_target, res_target = {"P1": (1, 8), "P2": (2, 24), "P3": (4, 72), "P4": (8, 120)}[prio]
            # most tickets meet SLA; integration issues run slower (multi-team dependencies)
            slow = 1.6 if cat == "Integration" else 1.0
            first_resp_h = float(rng.gamma(2, resp_target * 0.35))
            resolve_h = max(first_resp_h + 0.25, float(rng.gamma(2, res_target * 0.3 * slow)))
            resolved = created + pd.Timedelta(hours=resolve_h)
            status = "Resolved" if resolved <= TODAY else "Open"
            ticket_rows.append({
                "ticket_id": f"TCK-{tid:05d}", "account_id": a.account_id, "created_at": created.round("min"),
                "description": text, "category": cat, "impact": impact, "urgency": urgency,
                "first_response_h": round(first_resp_h, 2),
                "resolved_at": resolved.round("min") if status == "Resolved" else pd.NaT,
                "status": status,
            })
        # CSAT surveys (1-5)
        for _ in range(rng.integers(3, 9)):
            score = int(np.clip(round(rng.normal(2.2 + 2.6 * engagement[i], 0.7)), 1, 5))
            csat_rows.append({"account_id": a.account_id, "score": score})

    accounts.to_csv(out / "accounts.csv", index=False)
    pd.DataFrame(usage_rows).to_csv(out / "usage_weekly.csv", index=False)
    pd.DataFrame(ticket_rows).to_csv(out / "tickets.csv", index=False)
    pd.DataFrame(csat_rows).to_csv(out / "csat.csv", index=False)
    print(f"Synthetic sample data written to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(Path(__file__).parent / "sample"))
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    generate(Path(a.out), a.seed)
