# SOP: Logging, prioritising and escalating customer tickets

**Purpose:** every customer request is captured completely, prioritised the same way and escalated on time.
**Applies to:** service-desk analysts and customer success associates. **Tool support:** `csops.triage`.

## 1. Receive and validate
1. Confirm who is raising the request: name, account ID, role, contact details. Check that the account is active.
2. Restate the issue to the customer in one sentence and confirm it.
3. Search open tickets for duplicates. If one exists, link the new request to it instead of logging a new ticket.

## 2. Log (minimum fields)
| Field | Example |
|---|---|
| Account ID / user | ACC-014 / field rep R512 |
| Description (what, where, since when) | "Orders captured offline since 9 AM not syncing; 14 reps in territory T22" |
| Category | Login & access · Data sync · Order capture · Reports & dashboards · Configuration · Integration |
| Impact (1 high – 3 low) | 1 = many users or revenue blocked; 2 = a team affected; 3 = one user or a cosmetic issue |
| Urgency (1 high – 3 low) | 1 = needed now / no workaround; 2 = needed today; 3 = can wait |
| Evidence | screenshots, error text, app version, device |

The suggested category comes from the classifier (`train_category_model`); **the analyst confirms or corrects it.**

## 3. Prioritise
| | Urgency 1 | Urgency 2 | Urgency 3 |
|---|---|---|---|
| **Impact 1** | P1 | P2 | P3 |
| **Impact 2** | P2 | P3 | P4 |
| **Impact 3** | P3 | P4 | P4 |

| Priority | First response | Resolution target |
|---|---|---|
| P1 | 1 h | 8 h |
| P2 | 2 h | 24 h |
| P3 | 4 h | 72 h |
| P4 | 8 h | 120 h |

## 4. Escalate (`escalations()` applies these rules automatically)
- **Every open P1** → support lead immediately (phone, then ticket note).
- **Any open ticket past its SLA** → support lead, with the reason and the next update time.
- **3 or more P1/P2 tickets from one account in 14 days** → that account's customer success manager. This is an account-health signal, not just a ticket problem.
- Write down *who* was told, *when* and *what was agreed*.

## 5. Update and close
- Update the customer at least once per response-target interval until resolved.
- Close only after the customer confirms, or after 2 follow-ups with no reply (note this on the ticket).
- Add a knowledge-base note if the fix is reusable.

## 6. Review (weekly)
Run `python run_analysis.py` and review: SLA breach rate by priority and category, open escalations, and the accounts flagged *At risk / Critical* in `reports/summary.md`.
