# Workshop findings — Business Analytics team response

> **Step 2 of the Week-2 workshop sequence.** Profiling pass and business-problem ranking produced by the BA team (role-played via Cursor per [`../ROLE_AND_SCOPE.md`](../ROLE_AND_SCOPE.md)) using the CSV snapshot in the repo root.
>
> Numbers in this doc are produced by [`../scripts/profile_dataset.py`](../scripts/profile_dataset.py) and dumped to `profile_output.json`. Re-run that script after any CSV refresh and this doc is easy to diff.
>
> Downstream: the agreed output of this doc feeds [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md).

---

## 0. Meta

| Field | Value |
|-------|-------|
| Workshop date | 2026-04-21 |
| Attendees | Director of Analytics, Sr. BA, Data Scientist, Google Cloud SE |
| Dataset snapshot | `factSales.csv` (23,502 rows), 12 dim CSVs — see brief §3 |
| Tooling used for profiling | Python 3.13 / pandas (`scripts/profile_dataset.py`), small MySQL pilot on Docker |

---

## 1. Data profiling summary

### 1.1 Fact table — `factSales`

| Metric | Value | Notes |
|--------|-------|-------|
| Row count | **23,502** | Matches expectation |
| Distinct orders (`ORDER_KEY`) | **5,009** | Matches expectation |
| Distinct customers (`CUSTOMER_KEY`) | **793** | Matches expectation |
| Distinct products (`PRODUCT_KEY`) | **1,894** | Matches expectation |
| `SALES` — min / median / max | **$0.44 / $56.70 / $22,638.48** | No zero or negative `SALES` rows |
| `SALES` — total | **$5,533,956.67** | Across full 4-year window |
| `DISCOUNT` — distribution | 0%: 11,124 · 10–20%: 8,980 · 20–30%: 516 · 30–40%: 621 · 40–50%: 119 · 50–60%: 353 · 60–70%: 748 · 70–80%: 741 | Max discount 0.80; a bimodal shape — most lines are either undiscounted or ~20% off, with a long tail of heavy 60–80% markdowns |
| `PROFIT` — % negative lines | **17.95%** | Concentrated in `Tables` (−$33.8K), `Bookcases` (−$10.0K), `Supplies` (−$2.8K); see §1.4 |
| `PROFIT` — total | **$700,676.74** (≈ 12.66% margin) | Overall profit per order median $29.34 |
| `SALES ≈ unit_price × QUANTITY × (1 − DISCOUNT)` holds? | **Approximately — 96.6% of products have a stable implied unit price (CV < 5%).** | 3.4% of products show price variation we should flag (promo pricing or data error) |

### 1.2 Order header — `orderDim`

| Metric | Value | Notes |
|--------|-------|-------|
| `ORDER_DATE` range | **2014-01-03 → 2017-12-30** | 4 full calendar years |
| Orders per month (min / mean / max) | **28 / 104.4 / 261** | Clear seasonality — peak months >2× the floor |
| Ship lead time median by mode | Same Day **0d** · First Class **2d** · Second Class **3d** · Standard Class **5d** | Clean and consistent with labels |
| Ship-mode mix | **Standard 59.8% · Second 19.2% · First 15.7% · Same Day 5.3%** | Standard dominates; Same Day is the tail |

### 1.3 Customer / segment

| Metric | Value | Notes |
|--------|-------|-------|
| Customers per segment | **Consumer 409 · Corporate 236 · Home Office 148** | Consumer ≈ 51% of customer base |
| Orders per customer — distribution | **1-order 1.5% · 2-order 4.3% · 3+ orders 94.2%** | Median 6 orders per customer, max 17 — this is a repeat-buyer dataset across 4 years |
| PII columns present | **`CUSTOMER_NAME`** in `customerDim` | Recommend hashing or excluding from the analytics layer (see §4.3) |

### 1.4 Product hierarchy

| Metric | Value | Notes |
|--------|-------|-------|
| Products per sub-category (min/max) | **13 / 284** | Wide spread; some sub-categories are long-tail |
| Sub-categories per category | **Furniture 4 · Office Supplies 9 · Technology 4** | 17 sub-categories total |
| Top 5 sub-categories by `SUM(SALES)` | Phones $859,811 · Chairs $747,375 · Storage $501,500 · Accessories $479,561 · Binders $461,842 | Top 5 ≈ 55% of revenue |
| Top 5 sub-categories by `SUM(PROFIT)` | Accessories $124,658 · Copiers $123,169 · Phones $98,850 · Paper $84,658 · Binders $57,277 | Note: `Phones` and `Chairs` are top-5 by sales but `Chairs` falls out of top-5 by profit |
| **Negative-profit sub-categories** | **Tables −$33,771 · Bookcases −$10,034 · Supplies −$2,835** | These three bleed $46.6K in aggregate — a clear guardrail target |

### 1.5 Geography

| Metric | Value | Notes |
|--------|-------|-------|
| Regions present | **Central, East, South, West** | Single country (United States) |
| States / cities covered | **49 states · 531 cities** | |
| Revenue by region | **West $2.32M · East $1.85M · Central $935K · South $423K** | West is **42.0%** of total sales |
| Profit by region | **West $395.5K · East $240.8K · South $46.5K · Central $17.9K** | Central has highest sales share of negative-profit rows — worth calling out |

### 1.6 Referential integrity

| Check | Result |
|-------|--------|
| Orphan `ORDER_KEY` in `factSales` | **0** |
| Orphan `CUSTOMER_KEY` in `factSales` | **0** |
| Orphan `PRODUCT_KEY` in `factSales` | **0** |
| Orphan `GEOGRAPHY_KEY` in `factSales` | **0** |
| Duplicate `SALES_KEY` | **0** |

The star schema is clean: every fact FK resolves, `SALES_KEY` is unique. We can load as-is.

---

## 2. Candidate business problems (ranked)

| Rank | Problem | Framing | Business value | Data support |
|------|---------|---------|----------------|--------------|
| 1 | Teams disagree on monthly revenue / margin by region × ship mode because every team builds it from spreadsheets with different rules | A — migration / trust | **High** — unblocks every downstream report, and the margin story is non-obvious (Central earns 4.8× less profit than West on half the sales) | **Strong** — all fields present, RI clean, 4 years of data, no missing months |
| 2 | Unprofitable product mix: 17.95% of lines and 3 sub-categories (`Tables`, `Bookcases`, `Supplies`) are net-negative profit despite solid sales | A — trust / guardrail | **High** — directly actionable (discount policy, SKU review). Also protects the primary KPI from being optimized into a margin hole | **Strong** — `PROFIT` and `DISCOUNT` per line are complete |
| 3 | "Are customers exploring the catalog or buying single-category?" — using *distinct categories per order* as a weak engagement proxy | B — engagement depth | **Medium** — proxy only, no clickstream, can't separate browsing from buying | **Partial** — usable signal but noisy; real answer needs event data (Phase 2) |

**Recommended top problem:** Give the Director of Analytics and the regional GMs **one trusted, daily-refreshed view of net revenue and profit by month × region × ship mode**, with signed-off definitions, replacing the four spreadsheets they argue about today.

**Why this one wins:**
- The data fully supports it — 4 years, zero orphans, zero duplicate `SALES_KEY`, clean ship-mode and region dimensions.
- The business impact is visible in the profile itself: **West earns 42% of revenue but 56% of profit**; **Central earns 16.9% of revenue but only 2.6% of profit**. That disparity is the kind of finding the customer is currently missing.
- It's a Scenario A (migration / trust) problem, which is the right fit for a 90-day GCP pilot — small, credible, and a springboard for Phase 2.
- It is expressible as a single SQL aggregate (`fact_sales_monthly_region`) that is cheap on the MySQL pilot and trivial to lift-and-shift to BigQuery.
- Problem #2 (unprofitable mix) naturally becomes the **guardrail** on the primary KPI, so we get two valuable artifacts from one pilot.

---

## 3. Proposed KPI contract (for the recommended problem)

### 3.1 Primary KPI

| Field | Value |
|-------|-------|
| **Name** | Trusted net revenue by month × region × ship mode |
| **Business definition** | Total customer-invoiced revenue, at order-line grain, aggregated to month × region × ship mode, using the signed-off schema in `sql/02_enriched_fact_view.sql`. |
| **Formula** | `SUM(factSales.SALES)` at line grain, joined to `orderDim.ORDER_DATE` (bucketed to month), `geographyDim → regionDim` (region), and `orderDim.SHIPMODE_ID → shipModeDim` (ship mode). |
| **Grain** | Month × region × ship mode |
| **Filters** | Exclude any future-dated orders (`ORDER_DATE > today`); no `SALES <= 0` rows exist in the snapshot so no filter needed today, but the view should enforce `SALES > 0` defensively. |
| **Slice dimensions** | `segment`, `category`, `sub_category`, `state`, `city` |
| **Refresh SLA** | Daily batch, <24h staleness (landing → staging → warehouse) |
| **Owner (business)** | Director of Analytics |
| **Owner (data)** | Data Platform lead |

### 3.2 Secondary KPIs

| # | Name | Definition | Grain | Why it matters |
|---|------|------------|-------|----------------|
| 1 | Profit margin % | `SUM(PROFIT) / SUM(SALES)` | Month × region | Surfaces the West vs Central story directly; baseline 12.66% overall |
| 2 | Top-5 sub-category share of revenue | `SUM(SALES)` of top-5 sub-categories ÷ total `SUM(SALES)` | Month | Concentration metric — current value ≈ 55%; regression here is early warning of mix change |

### 3.3 Guardrail KPI

| Field | Value |
|-------|-------|
| **Name** | % negative-profit order lines |
| **Definition** | `COUNT(lines where PROFIT < 0) / COUNT(lines)` |
| **Current baseline** | **17.95%** across the snapshot, concentrated in `Tables`, `Bookcases`, `Supplies` |
| **Threshold** | Alert if the weekly value rises >2 percentage points above the trailing 8-week mean, **or** if any single sub-category crosses into negative weekly profit for 2 consecutive weeks |

### 3.4 Aggregate fact tables we recommend

| Aggregate | Grain | Measures | Why |
|-----------|-------|----------|-----|
| `fact_sales_monthly_region` | month × region × ship mode | `SUM(SALES)`, `SUM(PROFIT)`, `SUM(QUANTITY)`, `COUNT(DISTINCT ORDER_KEY)` | Powers the primary KPI dashboard; already scaffolded in `../sql/03_aggregate_monthly_region.sql` |
| `fact_sales_monthly_category` | month × category × sub_category | `SUM(SALES)`, `SUM(PROFIT)`, `SUM(QUANTITY)`, `COUNT(lines where PROFIT < 0)` | Powers guardrail KPI and top-5 concentration metric |
| `fact_sales_monthly_customer_segment` | month × segment | `SUM(SALES)`, `SUM(PROFIT)`, `COUNT(DISTINCT CUSTOMER_KEY)` | Cheap cohort view; answers "is Consumer growing faster than Corporate?" for the Director |

---

## 4. Data gaps and risks

### 4.1 What this dataset **cannot** answer

- True engagement (sessions, page views, add-to-cart) — no event data present.
- Returns, refunds, cancellations — no returns feed.
- Inventory, stockouts, carrier performance.
- Cross-country comparison — single-country extract (United States only).
- Marketing attribution — no campaign or channel dimension.

### 4.2 Data-quality issues found

| Severity | Issue | Affected rows | Proposed fix |
|---|---|---|---|
| Low | 3.4% of products show implied unit-price variation >5% (promo pricing or entry error) | ~64 products | Review in BA sign-off; if intentional promo behavior, add `LIST_PRICE` column upstream |
| Low | `CUSTOMER_NAME` is PII in `customerDim` | All 793 customers | Mask / hash in the analytics schema; do not expose in downstream views (see §4.3) |
| Info | 17.95% of lines are negative-profit | 4,219 rows | Not a data error — this is the finding that justifies the guardrail KPI |

### 4.3 Risks if we ship this KPI as-is

- **Margin blindness**: aggregating `SUM(SALES)` without `SUM(PROFIT)` next to it hides the Central region's collapse from 16.9% of revenue to 2.6% of profit. Always expose profit and margin on the same dashboard.
- **PII exposure**: `CUSTOMER_NAME` is only needed for operational lookups, not for revenue aggregates — role-scope analytics access (BigQuery column-level policy / Looker row-level perms when we migrate).
- **Undefined source refresh contract**: the CSVs have no SLA today. We need a named source-of-truth and a land-file SLA before day-1 of the pilot.
- **Discount tail**: ~2,000 lines (~8.5%) carry 60–80% discounts — most of the negative-profit tail lives here. The dashboard must make that visible or users will optimize volume into a loss.

### 4.4 What we'd need in Phase 2 to close the gaps

- Event / clickstream landing (GA4 export → Cloud Storage → BigQuery).
- Returns and fulfillment feeds.
- A customer-identity resolution step before computing repeat behavior at the person level.
- A `LIST_PRICE` or promo-flag column upstream to cleanly separate "priced lower" from "discounted".

---

## 5. Answers to the brief's questions

| # | Question | Answer |
|---|----------|--------|
| 1 | Actual date range of `ORDER_DATE`? | **2014-01-03 → 2017-12-30** (4 full years, 48 months, orders in every month) |
| 2 | % of fact rows with negative `PROFIT`? | **17.95%** (4,219 of 23,502 lines); concentrated in `Tables`, `Bookcases`, `Supplies` |
| 3 | `SALES` formula consistency? | Holds for **96.6%** of products under `SALES ≈ unit_price × QUANTITY × (1 − DISCOUNT)`; remaining 3.4% show promo-pricing drift that we're flagging but not blocking on |
| 4 | Orphan foreign keys? | **None.** `ORDER_KEY`, `CUSTOMER_KEY`, `PRODUCT_KEY`, `GEOGRAPHY_KEY` all 100% resolve; `SALES_KEY` has 0 duplicates |
| 5 | PII columns in `customerDim`? | **`CUSTOMER_NAME`**. Recommend masking in the analytics schema and restricting raw-name access to operational roles only |
| 6 | Scenario A vs B — which matters more now? | **A (trusted revenue/margin migration).** B (engagement) is a proxy-only story without event data — park it for Phase 2 |
| 7 | Is "distinct categories per order" a defensible engagement proxy? | **Weakly.** It's directionally informative but conflates "large basket" with "exploration". Do not sign a KPI contract on it |
| 8 | What can't this dataset say about engagement? | See §4.1 — no sessions, no clickstream, no cart events, no search terms, no returns |
| 9 | Primary KPI contract | See §3.1 |
| 10 | Guardrail KPI | See §3.3 (% negative-profit lines, baseline 17.95%) |
| 11 | Aggregate tables for MySQL pilot | See §3.4 (three aggregates) |
| 12 | Minimum dashboard to convince Director of Analytics in 90 days | Monthly revenue + margin by region × ship mode, with a guardrail tile showing % negative-profit lines and the three problem sub-categories called out by name |

---

## 6. Recommendation handed back to the SE

> Go with Scenario A (trusted revenue/margin migration) as the 90-day pilot primary. The data is clean (0 orphans, 0 duplicate `SALES_KEY`, 4 years of complete months), and the business story is visible in the profile itself — **West earns 42% of revenue and 56% of profit, Central earns 17% of revenue but only 2.6% of profit.** Ship "net revenue by month × region × ship mode" as the primary KPI, add "% negative-profit lines" as the guardrail (baseline 17.95%, driven by `Tables`, `Bookcases`, `Supplies`), and build the three aggregates in §3.4. Scope Scenario B (engagement depth) as a Phase-2 candidate contingent on landing event data.

---

## 7. Next step

Feed the agreed items (recommended problem, primary KPI, guardrail, aggregates, phase-2 scope) into [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md), which is the signed-off contract the GCP architecture in [`../docs/CLOUD_ARCHITECTURE.md`](../docs/CLOUD_ARCHITECTURE.md) will be built against.
