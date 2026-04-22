# Pitch deck — 90-day GCP pilot for the fictional Wayfair-class retailer

> Slide-by-slide narrative for the Solutions Engineer's meeting with the **Director of Analytics** and her leadership team. This is what you *present*; [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) is what you *leave behind*.
>
> Every claim below is sourced from the workshops — [`../workshops/02_BA_WORKSHOP_FINDINGS.md`](../workshops/02_BA_WORKSHOP_FINDINGS.md), [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md), [`../workshops/05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md), [`../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md).
>
> Intended length: **12 slides, 25 minutes + 15 minutes Q&A.**

---

## Slide 1 — Title

**One trusted view of revenue and margin, on Google Cloud, in 90 days.**

*Google Cloud Solutions Engineering · pre-sales pilot proposal · [customer name] · [date]*

Speaker note: Establish the ask up front. We are not here to sell a platform — we are here to propose a pilot that solves one named problem.

---

## Slide 2 — What we heard from your teams

Two half-day workshops with your BA and DS teams against your own data (`factSales.csv`, 23,502 lines, 2014–2017):

- **"Every team builds monthly revenue and margin differently."** Four spreadsheets, four answers.
- **"We can't tell the story of *why* one region is winning."**
- **"We suspect discounting is hurting margin, but we can't prove it at the line level."**

*Three concrete questions. All three are answerable with the data you already have.*

---

## Slide 3 — What the data actually says (finding 1 — regions)

> **West earns 42% of your revenue and 56% of your profit.**
>
> **Central earns 17% of your revenue but only 2.6% of your profit.**

| Region | Sales | % | Profit | % | Neg-profit line rate |
|---|---|---|---|---|---|
| West | $2,324,975 | 42.0% | $395,520 | 56.4% | **6.7%** |
| East | $1,850,967 | 33.4% | $240,793 | 34.4% | 19.8% |
| Central | $935,375 | 16.9% | $17,912 | **2.6%** | **37.7%** |
| South | $422,639 | 7.6% | $46,452 | 6.6% | 17.5% |

Speaker note: this slide lands the hook. This is the story no one in the room has seen on one page. Source: [`02_BA_WORKSHOP_FINDINGS.md`](../workshops/02_BA_WORKSHOP_FINDINGS.md) §1.5, [`05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) §2.3.

---

## Slide 4 — What the data actually says (finding 2 — the discount cliff)

> **Below 20% discount: 0.6% of lines lose money.**
>
> **At/above 30% discount: 96% of lines lose money.**

| Discount band | Margin | % lines losing money |
|---|---|---|
| 0% | **+29.2%** | 0.0% |
| 10–20% | +12.2% | 13.6% |
| **20–30%** | **−10.5%** | **92.1%** |
| 30–50% | −21.3% | 90.1% |
| 50%+ | ≤ −92% | **100%** |

**70.7% of *all* negative-profit lines come from the discount ≥30% band.**

Speaker note: this is the single most actionable finding in the whole dataset. We're not using a model to discover it — the rule is already there. The model just automates it and catches the per-SKU exceptions. Source: [`05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) §2.1.

---

## Slide 5 — What the data actually says (finding 3 — customers, growth, seasonality)

Three supporting beats for credibility:

- **Growth is real**: +11.5% → +25.6% → +18.4% YoY sales over 2014–2017. You can forecast this.
- **Seasonality is strong**: Nov peak is **6.9×** the Feb trough. A simple forecast already beats spreadsheet extrapolation.
- **19% of your customers (151 of 793) have negative lifetime profit.** A concrete, fixable segment.

Speaker note: these are the "and there's more" slides. Source: [`05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) §1.1, §1.2, §3.1.

---

## Slide 6 — The 90-day pilot contract (what you get)

**One primary KPI, one guardrail, two forward-looking layers.**

| | |
|---|---|
| **Primary KPI** | Trusted net revenue by **month × region × ship mode**, refreshed daily, signed-off definition |
| **Guardrail** | % negative-profit order lines, weekly, with per-sub-category and per-region drilldown |
| **Forecast layer** | 3-month ahead revenue forecast by region |
| **Discount-policy layer** | Every new line scored nightly: "likely to lose money? yes/no and why" |

This is locked in [`03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md) and [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md). Nothing on this slide is vapour.

---

## Slide 7 — The pilot architecture (one picture)

```
 Your CSVs
    │  (daily SFTP drop)
    ▼
 Cloud Storage (raw/YYYY/MM/DD/)
    │  (Dataflow templated batch)
    ▼
 Cloud SQL for MySQL  ─── serves the BA KPI + guardrail to Looker
    │  (nightly export)
    ▼
 BigQuery (raw mirror → curated → BQML)
    │
    │  E1 ARIMA_PLUS forecast
    │  E2 Boosted-tree discount classifier
    │  E3 Logistic-reg customer loss flag
    ▼
 Looker dashboard (one dashboard, 5 tiles, 5 users)
```

What we're **not** building: Vertex AI endpoints, Pub/Sub streams, Feature Store, multi-region BQ, Airflow. Each is explicitly scoped out with the data gap that would justify it — [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) §2.2.

**Pilot running cost**: ≈ $180/month of GCP services (ex-Looker), list pricing. See [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) §5.

---

## Slide 8 — Timeline and success gates

12-week plan, 3 reviews with you:

| Week | Milestone | Review |
|---|---|---|
| 1–2 | Provision, load star schema, aggregates live on Cloud SQL | — |
| 3–4 | Nightly batch, BigQuery curated, Looker connected | — |
| **5** | **KPI + guardrail tiles live** | **Mid-pilot review #1 — you see the numbers above on a live dashboard** |
| 6–7 | E2 discount classifier, E1 forecast tile | — |
| **8** | **Forecast + classifier live** | **Mid-pilot review #2** |
| 9–11 | E3 customer loss flag, E4 DQ watcher, cutover drill | — |
| **12** | **Sign-off review** | **Success gates checked, Phase-2 proposal** |

**Success is falsifiable.** Eight gates in [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) §6 — KPI matches legacy within 1%, SLA hit for 20 days, E1 beats seasonal-naive by 20%, E2 beats single-rule baseline by 5pp AUC-PR, E3 beats baseline recall by 10pp, PII masking enforced, restore drill completed.

---

## Slide 9 — What this unlocks for you (the Director of Analytics' view)

Before the pilot:
- Four spreadsheets, four answers. Monthly reconciliation takes days.
- Discount policy is set by sub-category leaders with no live margin visibility.
- Customer health conversation is anecdotal.

After the pilot:
- **One number per region per month**, signed-off, auto-refreshed.
- **Nightly flag** of every line that's likely to lose money — drives the weekly discount-policy review.
- **Named list** of the 151 unprofitable customers with the features that explain why — hands the CRM team a concrete worklist.
- **Forward view**: a 3-month revenue forecast per region on the same dashboard as the trusted actual.

This is Scenario A (trust + migration) from the discovery framing. Scenario B (engagement depth) is parked deliberately because the data can't support it without events — see Phase 2.

---

## Slide 10 — Phase 2 — what the pilot unlocks

The pilot is the **foundation**. These are the conversations it makes credible:

| Phase 2 capability | Triggered by | GCP surface it pulls in |
|---|---|---|
| Event-driven engagement (Scenario B, properly) | GA4 / clickstream landing | Pub/Sub + Dataflow streaming |
| Returns / cancellation risk | Returns feed from OMS | Datastream + BQML |
| Product recommender | Basket + browse events | Vertex AI + Feature Store + Matching Engine |
| Identity-resolved churn | Customer-identity graph | Dataplex + Vertex AI |
| Checkout-time discount decisioning | Pricing system integration | Vertex AI online endpoint + Apigee |
| Warehouse elevation: BQ becomes primary, Cloud SQL retires | Pilot success at day 90 | BQ slot reservations, Looker at scale |

Each Phase-2 item is bound to a **specific data gap** we identified — [`05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) §4.1 and [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) §7.

---

## Slide 11 — Why Google Cloud specifically (in 30 seconds)

- **BigQuery ML** means your DS team delivers E1–E3 in SQL, on the same warehouse the BA team is reading — no infrastructure detour.
- **Cloud SQL for MySQL** is a low-risk pilot perimeter — your team keeps using the SQL they already write.
- **Looker** sits on top of both Cloud SQL and BigQuery without data movement.
- **Dataflow + Cloud Storage + Cloud Monitoring** are the boring, battle-tested parts of the pipeline; we don't sell you exotic components.
- **Governance** — column-level policy tags, Cloud Audit Logs, IAM — native, not bolted on.

Speaker note: this slide is for the IT/security principal in the room. Keep it brief.

---

## Slide 12 — Ask

We propose:

1. **Sign off the KPI contract in [`03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md)** as-is, with your names on §5.
2. **Green-light the 90-day pilot** against the architecture in [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md), GCP spend ceiling ≈ $500/month for the pilot window (3× the estimate for buffer).
3. **Name two owners on your side**: Director of Analytics (business) + Data Platform lead (technical), to pair with our SE + MLE for the 12 weeks.
4. **Lock three 30-minute review slots**: week 5, week 8, week 12.

If the week-12 gates are met, we open the Phase-2 conversation from slide 10 on your data, with your numbers.

---

## Appendix A — artifacts we leave with you today

| File | What it is |
|---|---|
| [`../workshops/02_BA_WORKSHOP_FINDINGS.md`](../workshops/02_BA_WORKSHOP_FINDINGS.md) | Full BA profiling output — every number on slides 3–5 |
| [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md) | Signed-off KPI contract (pending names in §5) |
| [`../workshops/05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) | DS findings: seasonality, discount cliff, customer Pareto, anomalies |
| [`../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md) | Ranked experiment backlog with pass/fail metrics |
| [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) | Full reference architecture with traceability |
| [`../sql/`](../sql) | MySQL-ready DDL, aggregate tables, guardrail views, E2 baseline rule |
| [`../sql/bqml/`](../sql/bqml) | BigQuery ML training + scoring for E1, E2, E3 |

## Appendix B — risks we have named (not hidden)

| Risk | Named in | Mitigation in pilot |
|---|---|---|
| PII in `CUSTOMER_NAME` | BA 02 §4.3 | Column-level policy tag, IAM-scoped role |
| Promo-price drift in 3.4% of SKUs | BA 02 §4.2 | Flagged in nightly DQ report; not a blocker |
| Wednesday sales suppression | DS 05 §1.3 | Blocks daily (not monthly) modeling; deferred |
| 12 Same-Day orders with lead > 0 | DS 05 §6 | Low severity; reported, not blocked on |
| Top 1% of lines = 18.6% of sales | DS 05 §6 | Use log-transform / Huber loss in any regression |
| No SLA on source CSVs today | BA 02 §4.3 | **Customer to commit land-file SLA by week 2** |

The last row is the only risk that is on the **customer's** side to resolve.
