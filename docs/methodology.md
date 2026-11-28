# Methodology

## Health score (0–100)
| Component | Signal | Scoring | Weight |
|---|---|---|---|
| Adoption | avg active users (last 4 weeks) ÷ licensed seats | 80% or more → 100 | 35% |
| Trend | change in active users, last 4 vs previous 4 weeks | −20% → 0, 0% → 50, +20% → 100 | 15% |
| Support load | P1/P2 tickets in last 30 days per 100 seats | 100 − 25 × rate | 15% |
| SLA | share of the account's tickets without an SLA breach | × 100 | 10% |
| CSAT | average survey score (1–5) | (CSAT − 1) ÷ 4 × 100 | 25% |

RAG: Green ≥ 70, Amber 50–70, Red < 50. **Renewal risk:** Critical = Red and renewal ≤ 90 days; At risk = Red, or Amber and renewal ≤ 90 days.

The weights are judgment calls, a starting point for a CS team to tune. Validate them by checking whether past churned accounts would have scored low.

## Ticket priority and SLA
ITIL-style impact × urgency matrix (see the SOP). Open tickets older than their resolution target count as breached.

## Categorisation model
TF-IDF (1–2-word n-grams) + logistic regression, 75/25 stratified split. The sample text is template-generated, so held-out accuracy (~100%) overstates real-world performance. The unit test also checks new, unseen phrasings. In production: retrain on real tickets, monitor accuracy weekly, and route low-confidence predictions to a person.
