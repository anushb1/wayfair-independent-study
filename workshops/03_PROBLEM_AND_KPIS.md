# Problem statement & KPI contract (signed-off)

> **Step 3 of the Week-2 workshop sequence.** This is the **short, committed** artifact produced **after** the workshop. It takes the BA team's recommendation from [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) and locks it in as the contract the 90-day GCP pilot is built against.
>
> Downstream readers:
> - [`../docs/CLOUD_ARCHITECTURE.md`](../docs/CLOUD_ARCHITECTURE.md) — architecture is justified against these KPIs.
> - `../sql/examples/` — every KPI here must be expressible as SQL against the star schema.
> - Any demo / presentation deck (per `Questions` line 40) opens with §1 of this doc.

Keep this file **short**. If a section grows, push the detail back into the findings doc.

---

## 1. The problem (one paragraph)

The Director of Analytics and the four regional GMs cannot agree on **monthly net revenue and profit margin by region and ship mode**, because every team derives them from spreadsheets with different rules. The profile shows the disagreement matters: **West earns 42% of revenue and 56% of profit, while Central earns 17% of revenue but only 2.6% of profit** — a story no one can act on until everyone sees the same number. In 90 days we will give them **one** trusted view of net revenue and margin, refreshed daily, with signed-off definitions, running on Google Cloud (BigQuery + Looker), backed by a guardrail that surfaces the 17.95% of order lines that are currently unprofitable.

---

## 2. In / out of scope for the pilot

| In scope | Out of scope (Phase 2+) |
|----------|-------------------------|
| US Superstore CSV snapshot (23,502 lines, 2014-01-03 → 2017-12-30) | Clickstream / event data (GA4 export) |
| Daily batch refresh from landing (GCS) to warehouse (BigQuery) | Returns, refunds, cancellations |
| Primary KPI (§3.1) + Guardrail KPI (§3.2) + 2 secondary KPIs (§3.3) | Multi-country extracts, supplier / inventory feeds |
| One Looker dashboard for Director of Analytics + 4 regional GMs | Marketing attribution / campaign dimension |
| PII masking of `CUSTOMER_NAME` in the analytics schema | Customer-identity resolution across sources |

---

## 3. KPI contract

### 3.1 Primary KPI

| Field | Value |
|-------|-------|
| Name | Trusted net revenue by month × region × ship mode |
| Business definition | Total customer-invoiced revenue at order-line grain, rolled up to month × region × ship mode using the signed-off schema in `sql/02_enriched_fact_view.sql`. |
| Formula (against star schema) | `SUM(factSales.SALES)` joined to `orderDim.ORDER_DATE` (month), `geographyDim → regionDim.REGION`, and `orderDim.SHIPMODE_ID → shipModeDim.SHIP_MODE` |
| Grain | Month × region × ship mode |
| Slice dimensions | segment, category, sub_category, state, city |
| Refresh SLA | Daily batch, <24h staleness |
| Business owner | Director of Analytics |
| Data owner | Data Platform lead |

Current baseline (full snapshot, 2014–2017): `SUM(SALES) = $5,533,956.67`, overall profit margin **12.66%**.

### 3.2 Guardrail KPI

| Field | Value |
|-------|-------|
| Name | % negative-profit order lines |
| Definition | `COUNT(lines where PROFIT < 0) / COUNT(lines)` — computed per week, sliced by sub-category |
| Current baseline | **17.95%** across the snapshot; driven by `Tables` (−$33.8K), `Bookcases` (−$10.0K), `Supplies` (−$2.8K) |
| Alert threshold | Alert if weekly value rises **>2 pp** above trailing 8-week mean, **or** any sub-category posts negative weekly profit for 2 consecutive weeks |

### 3.3 Secondary KPIs (max 2)

| Name | Definition | Why it's worth tracking |
|------|------------|------------------------|
| Profit margin % | `SUM(PROFIT) / SUM(SALES)` by month × region | Makes the West-vs-Central profit disparity visible; stops users optimizing revenue into a margin hole |
| Top-5 sub-category share of revenue | Revenue from top-5 sub-categories ÷ total revenue, by month | Concentration metric (baseline ≈ 55%); regressions here are early warning of mix change |

---

## 4. Success criteria for the 90-day pilot

A ✅ on every row below = pilot is considered successful and a case for expansion on GCP (BigQuery, Looker) is credible.

- [ ] Primary KPI value matches the customer's legacy spreadsheet within **±1%** for the last full month of the snapshot (Dec 2017).
- [ ] Daily batch refresh meets the <24h SLA in §3.1 for **20** consecutive business days.
- [ ] Guardrail KPI wired into alerting (Cloud Monitoring / Looker alert) with the Data Platform lead as named on-call.
- [ ] Dashboard accessible to the Director of Analytics and at least one regional GM, with `CUSTOMER_NAME` masked by column-level policy.
- [ ] Post-sales runbook (`../docs/CLOUD_ARCHITECTURE.md` §cutover / §ops) exists and has been dry-run at least once, including a restore-from-backup drill on the BigQuery dataset.

---

## 5. Sign-off

| Role | Name | Date |
|------|------|------|
| Director of Analytics (customer) | _pending workshop_ | _pending_ |
| Data Platform lead (customer) | _pending workshop_ | _pending_ |
| Google Cloud Solutions Engineer | _pending workshop_ | _pending_ |

> These are the only three TBDs remaining in this file. They exist because sign-off is a **human act** (names + dates on the contract), not a data question. Everything above is derived from the CSV snapshot via [`../scripts/profile_dataset.py`](../scripts/profile_dataset.py).

---

## 6. Traceability

| This section | Sourced from |
|--------------|--------------|
| §1 problem | findings §2 (recommended top problem) + §6 (recommendation) |
| §2 scope | findings §4.1 (what the data cannot answer) |
| §3 KPIs | findings §3 (proposed KPI contract) |
| §4 success criteria | findings §3.1 refresh SLA + §3.3 guardrail |
