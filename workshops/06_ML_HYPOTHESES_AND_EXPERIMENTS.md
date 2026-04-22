# ML hypotheses & experiment backlog (signed-off)

> **Step 6 of the Week-2 workshop sequence.** This is the **short, committed** DS artifact produced **after** the workshop. It takes the DS team's findings in [`05_DS_WORKSHOP_FINDINGS.md`](05_DS_WORKSHOP_FINDINGS.md) and locks in a ranked experiment backlog for the 90-day GCP pilot.
>
> Pairs with the BA track's [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md). BA owns the **trusted KPI**; DS owns the **models on top of it**.
>
> Downstream readers:
> - [`../docs/CLOUD_ARCHITECTURE.md`](../docs/CLOUD_ARCHITECTURE.md) — GCP architecture must justify the compute / serving surface each pilot experiment needs.
> - [`../sql/examples/`](../sql/examples) — every feature referenced here must be expressible against the star schema.

Keep this file **short**. Detail lives in [`05_DS_WORKSHOP_FINDINGS.md`](05_DS_WORKSHOP_FINDINGS.md).

---

## 1. Headline findings (one screen)

- **Growth is real.** Sales grew +11.5% → +25.6% → +18.4% YoY over 2014–2017; profit similarly up.
- **Seasonality is strong and exploitable.** Nov peaks at 6.9× Feb trough — a seasonal-naive baseline is already respectable, leaving room for a proper monthly forecast.
- **Discount has a cliff at 20%.** Below 20% discount, 0.6% of lines are negative-profit. At/above 30% discount, **96.3% of lines are negative-profit**. This one finding explains 70.7% of all negative-profit lines.
- **Central region is the profit hole.** 37.7% of Central lines are negative-profit vs 6.7% in the West.
- **19% of customers have negative lifetime profit.** A concrete, model-able segment.
- **Data-quality flags**: suspicious Wednesday suppression; 12 Same-Day orders with lead > 0. Both low severity but named.

---

## 2. Scope guardrails for the pilot

| In pilot (90 days, GCP) | Out of pilot (Phase 2+) |
|---|---|
| Monthly-grain time-series modeling on existing CSVs in BigQuery | Daily-grain forecasts (blocked on Wed anomaly + volume) |
| Line-level classifiers using transactional features only | Event-driven models (need clickstream) |
| Customer scoring on RFM + segment + region | Identity-resolved cross-device churn |
| BigQuery ML for training and batch inference; Looker for visual | Vertex AI endpoints, feature store, online serving |

---

## 3. Committed experiment backlog

Every experiment has a falsifiable success metric, a named baseline, a feature list expressible against the star schema, and a binary ship/don't-ship decision at pilot end.

### E1 — Monthly revenue forecast by region *(primary DS deliverable)*

| Field | Value |
|---|---|
| Hypothesis | We can forecast next-month revenue by region with MAPE materially better than seasonal-naive |
| Baseline | Seasonal-naive: predict (same month last year) × (trailing 12-month growth rate) |
| Target | **≥20% lower MAPE** than baseline on a 6-month rolling holdout |
| Grain | Month × region (4 series × 48 months → expand as new months land) |
| Features | `ORDER_DATE` (monthly), `REGION`, calendar month, year, holiday flags |
| Modeling approach | `BigQuery ML ARIMA_PLUS` (primary) ; Prophet via BQ Python UDF (sanity check) |
| Serving | Batch — write forecasts to `fact_sales_monthly_region_forecast` table; Looker reads it |
| Guardrail | Forecast must not widen intervals when the primary KPI improves — i.e. narrower CI on stronger months, not the opposite |
| Owner | Sr. DS + MLE |
| Ship/don't-ship decision | At day 75 of the pilot, on the 6-month holdout |

### E2 — Discount-policy guardrail classifier *(direct tie to BA guardrail KPI)*

| Field | Value |
|---|---|
| Hypothesis | Given line-level features, we can predict whether a line will be negative-profit at an operationally useful precision/recall trade-off |
| Baseline | Rule: "discount ≥ 30% → predict negative-profit" (one-feature rule). Current AUC-equivalent is high because the rule alone catches 70.7% of negatives at 96.3% precision |
| Target | **AUC-PR ≥ 5 pp above the single-rule baseline** with full feature set; precision @ 80% recall ≥ baseline precision |
| Grain | Order line |
| Features | `DISCOUNT`, `DISCOUNT ≥ 0.2` flag, `DISCOUNT ≥ 0.3` flag, `SUB_CATEGORY`, `CATEGORY`, `REGION`, `QUANTITY`, quantity bucket, segment, month, product-level historical loss rate |
| Modeling approach | `BigQuery ML BOOSTED_TREE_CLASSIFIER`; logistic regression for interpretability comparison |
| Serving | Batch scoring nightly; Looker tile flags high-probability loss lines for the Director of Analytics |
| Guardrail | Must not over-penalize sub-categories already on the watch list (Tables, Bookcases, Supplies); report per-sub-cat confusion matrix |
| Owner | Sr. DS |
| Ship/don't-ship decision | At day 60 of the pilot |

### E3 — Unprofitable-customer flag *(secondary)*

| Field | Value |
|---|---|
| Hypothesis | We can identify customers whose *next 12 months* will be net-negative profit, before it happens |
| Baseline | "Customer has been net-negative in the last 12 months" → predict same forward |
| Target | **Recall of the forward-negative class ≥ 10 pp above baseline** at equal precision |
| Grain | Customer |
| Features | RFM quartiles, segment, dominant region, dominant sub-category, avg discount, % of their lines in 30%+ discount band |
| Modeling approach | `BigQuery ML LOGISTIC_REG` (interpretable) |
| Serving | Monthly batch refresh; feed into the CRM/marketing team's existing contact list — not a customer-facing change |
| Guardrail | Do not act on predictions without business sign-off — this is a *flag*, not an automated contact block |
| Owner | Sr. DS + BA liaison |
| Ship/don't-ship decision | At day 80 of the pilot |

### E4 — Data-quality watcher *(always-on, cheap)*

| Field | Value |
|---|---|
| Hypothesis | Anomalies we flagged (Wed suppression, Same-Day lead > 0) are not transient |
| Baseline | None — observability metric, not a model |
| Target | Weekly report: day-of-week sales ratio, ship-mode-vs-lead mismatches, discount-band-vs-margin trend |
| Grain | Week |
| Tooling | Scheduled SQL in BigQuery + Looker alerts |
| Owner | MLE (and on-call rotation) |

### Phase 2 experiments (explicitly out of scope for the 90-day pilot)

- **P2-a** Event-driven engagement model (needs GA4 export into BigQuery).
- **P2-b** Sub-category-level daily revenue forecast (needs Wed anomaly resolved + higher volume).
- **P2-c** Returns / cancellation risk model (needs returns feed).
- **P2-d** Identity-resolved churn model (needs customer-identity graph).
- **P2-e** Product recommender (needs browse + basket events).

---

## 4. Features required (Phase 1)

All expressible against the existing star schema — no new ingest. Phase 2 needs a proper feature store (Vertex AI Feature Store candidate).

| Feature | Source | Used in |
|---|---|---|
| `ORDER_DATE` monthly bucket | `orderDim` | E1, E2, E3 |
| `REGION` | `regionDim` via `geographyDim` | E1, E2, E3 |
| `SUB_CATEGORY`, `CATEGORY` | `subCategoryDim`, `categoryDim` via `productDim` | E2, E3 |
| `DISCOUNT` and band flags (0.2, 0.3) | `factSales` | E2 |
| `QUANTITY` and bucket | `factSales` | E2 |
| `SEGMENT` | `segmentDim` via `customerDim` | E3 |
| RFM (recency / frequency / monetary) | derived from `factSales × orderDim` | E3 |
| Product-level trailing loss rate | derived | E2 |

---

## 5. Success criteria for the 90-day pilot (DS-side)

- [ ] E1 beats seasonal-naive MAPE by ≥20% on 6-month holdout.
- [ ] E2 beats the single-rule baseline on AUC-PR by ≥5 pp; delivered as a nightly Looker tile.
- [ ] E3 beats the "stay-the-same" baseline on forward-negative recall by ≥10 pp.
- [ ] E4 weekly data-quality report running in BigQuery with at least one owner on alert.
- [ ] Every model's training job is reproducible from a single SQL script checked into `../sql/models/`.
- [ ] No model's output contradicts the BA guardrail KPI — every deployed dashboard either shows both, or neither.

---

## 6. Sign-off

| Role | Name | Date |
|------|------|------|
| Head of Data Science (customer) | _pending workshop_ | _pending_ |
| MLE / Data Platform lead (customer) | _pending workshop_ | _pending_ |
| Google Cloud Solutions Engineer | _pending workshop_ | _pending_ |

---

## 7. Traceability

| This section | Sourced from |
|---|---|
| §1 headlines | findings §1, §2.1, §2.3, §3.1, §6 |
| §2 scope | findings §1.3, §1.4, §4, §8 |
| §3 E1 | findings §1 (time-series shape) |
| §3 E2 | findings §2.1 (discount cliff) + BA guardrail KPI in [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md) §3.2 |
| §3 E3 | findings §3 (customer Pareto + RFM) |
| §3 E4 | findings §6 (anomalies) |
