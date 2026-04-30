# 90-day GCP pilot — one trusted view of revenue and margin

> **First-pitch one-pager.** Based on two half-day workshops with your BA and DS teams against your own `factSales.csv` (23,502 lines, 2014–2017). Backed by [`PITCH_DECK.md`](PITCH_DECK.md), [`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md), and the workshop record in [`../workshops/`](../workshops/).

![One-pager — first-pitch visual](assets/ONE_PAGER.png)

---

## The opportunity, in your numbers

Three patterns we found in your data. Each is independently quantifiable.

> **The discount cliff.** At ≥30% discount, **96.3% of order lines lose money** — and that single band absorbed **−$250,928** of profit over the four-year sample (vs. **+$700,676** total profit earned). [05 DS findings §2.1]

> **A region you're under-earning on.** Central earns **17% of revenue but only 2.6% of profit**. Lifting Central's margin to South's level alone is worth roughly **$21K / year** of recovered profit on the sample. [02 BA findings §1.5]

> **Customers who cost you money.** **19% of customers (151 of 793)** have negative lifetime profit — a concrete, named worklist for CRM. [05 DS findings §3.1]

**The case for the pilot.** A nightly classifier that prevents *half* the ≥30% discount lines recovers **~18% of annualized profit** on the sample, sourced from a finding you can audit today. Applied at your real revenue, that lands at **0.7–1.5 percentage points of margin recovery, year 1** — eight figures of annual profit at Wayfair-class scale. The pilot's job is to put a hard, audited number on this in 90 days.

## What we'd build (four deliverables, 12 weeks)

1. **Trusted KPI** — net revenue by month × region × ship mode, signed-off, refreshed daily.
2. **Margin guardrail** — % negative-profit lines, weekly, drillable to sub-category × region.
3. **Forecast layer** — 3-month revenue forecast per region (BigQuery ML `ARIMA_PLUS`).
4. **Discount-policy classifier** — every new line scored nightly, "likely to lose money? yes / no and why" (BigQuery ML `BOOSTED_TREE`).

Architecture: Cloud Storage → Cloud SQL for MySQL → BigQuery + BigQuery ML → Looker. **Out of scope on purpose** (Vertex endpoints, Pub/Sub streams, Feature Store, multi-region BQ) — each tied to a Phase-2 data gap, not deferred for convenience. **Eight falsifiable success gates** ([`CLOUD_ARCHITECTURE.md`](CLOUD_ARCHITECTURE.md) §6): KPI matches your legacy spreadsheet within ±1%, daily SLA hit 20 days running, every model beats a stated baseline, PII masking enforced, restore drill completed.

## Cost and commercials

| | |
|---|---|
| **GCP run-rate at pilot volume** | ≈ **$180 / month**, list pricing |
| **Pilot GCP spend ceiling** (proposed) | **$500 / month** (3× buffer) |
| **Solutions Engineering** | Funded by Google Cloud Partner Engineering for the 12-week pilot — no professional-services PO required from your side |
| **Phase-2 envelope** (post-success) | Slot reservations + streaming + Vertex inference, low-five-figures / month band — the commercial conversation a successful pilot earns |

## Why Google Cloud specifically

BigQuery ML lets your DS team deliver every model **in SQL on the same warehouse the BA team reads** — no MLOps detour, no second platform. Cloud SQL for MySQL is a low-risk pilot perimeter (your team keeps the SQL they already write). Looker sits on both with no data movement. Governance — column-level policy tags, Cloud Audit Logs, IAM — is native, not bolted on.

## Risks named, and the one thing we need from you

PII in `CUSTOMER_NAME` (mitigated with column-level policy tag), 3.4% promo-price drift (flagged in DQ report, not a blocker), Wednesday sales suppression (defers daily modeling to Phase 2). The one open item on **your** side: **a land-file SLA on the source CSVs by week 2.**

## The ask

1. **Sign off the KPI contract** in [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md) §5.
2. **Green-light the 90-day pilot** at the spend ceiling above.
3. **Name two owners** on your side: Director of Analytics + Data Platform lead.
4. **Lock three 30-min review slots**: week 5, week 8, week 12.

If the week-12 gates are green, we open the Phase-2 conversation on **your data, with your numbers** — not a generic roadmap.
