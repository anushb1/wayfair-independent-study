# Workshop brief — Business Analytics team

> **Step 1 of the Week-2 workshop sequence.** This is the document **you (the Google Cloud Solutions Engineer)** send to the customer's **Business Analytics / Data Science team** **before** the working session. It hands them the dataset and the problem and asks them to come back with analysis, candidate KPIs, and a recommended problem statement.
>
> Context:
> - Role and scope: see [`../ROLE_AND_SCOPE.md`](../ROLE_AND_SCOPE.md) — **external Google Cloud SE**, fictional **home-furnishings e-commerce** customer ("Wayfair-style"), **GCP-only** architecture.
> - Scenarios: see [`../EXPLORATION.md`](../EXPLORATION.md) — Scenario A (migration + trusted analytics) and Scenario B (engagement KPIs).
> - Source prompt line: `Questions`, Week 2 — "Workshop with business analyst / data scientists … define the problem and KPI like time — for Wayfair driving engagement."
>
> Expected output of this step: the BA team returns [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) filled in.

---

## 1. Who is meeting and why

| | |
|--|--|
| **From (us)** | Google Cloud Solutions Engineer — pre-sales |
| **To (them)** | Customer's Business Analytics / Data Science team (Director of Analytics, senior BA, optional data scientist) |
| **Goal of the workshop** | Turn a raw retail star-schema dataset into a **defensible problem + KPI set** we can build a Google Cloud pilot around. |
| **Duration** | 60–90 min working session, preceded by ~1–2 hours of pre-read + profiling on their side. |
| **Deliverable from them** | [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) filled in. |

---

## 2. Business context (what we believe today)

The customer is a large **home-furnishings e-commerce** retailer (bulky delivery, deep catalog — "Wayfair-style"). Today:

- Teams disagree on **revenue, margin, and engagement** definitions.
- Reports are rebuilt from spreadsheets; **shipping / geography views** are fragile.
- Leadership wants to move analytics to **Google Cloud** and use that migration as a forcing function to agree on **one canonical model + trusted KPIs**.

We have **two candidate framings** we want the BA team to pressure-test (not pick blindly):

| ID | Framing | Primary question |
|----|---------|------------------|
| **A — Migration / trust** | One canonical star schema, trusted revenue/profit/shipping KPIs | *"Can every team answer revenue by month, region, and ship mode the same way?"* |
| **B — Engagement depth** | Cross-category discovery, repeat behavior, profit guardrail | *"Are customers exploring the catalog, or only single-category checkouts?"* |

The BA team should tell us which is **more valuable to the business right now** and whether the data supports it.

---

## 3. What we're handing them (the dataset)

Star schema extract — CSVs sit one level up in this repo. Cleaned copies land in `data/clean/` after running `scripts/clean_and_build_fact.py`. ERD: `../0. erd.png`.

### Fact

| File | Grain | Key measures | Approx rows |
|------|-------|--------------|-------------|
| `factSales.csv` | One row per **order line** | `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT` | ~23,502 |

### Dimensions

| File | Describes | Approx rows | Notes |
|------|-----------|-------------|-------|
| `orderDim.csv` | Order header | ~5,009 | **Time lives here** (`ORDER_DATE`, `SHIP_DATE`), plus `SHIPMODE_ID` |
| `customerDim.csv` | Customer | ~793 | **PII-sensitive** — handle accordingly |
| `segmentDim.csv` | Customer segment | 3 | e.g. Consumer / Corporate / Home Office |
| `productDim.csv` | Product | ~1,894 | Links to sub-category |
| `subCategoryDim.csv` | Sub-category | 17 | |
| `categoryDim.csv` | Category | 3 | Top of product hierarchy |
| `geographyDim.csv` | Geo roll-up | ~632 | city → state → region |
| `cityDim.csv` | City | ~604 | |
| `stateDim.csv` | State | ~49 | |
| `regionDim.csv` | Region | 4 | |
| `countryDim.csv` | Country | 1 | Single-country extract |
| `shipModeDim.csv` | Ship mode | 4 | |

### Join picture (logical)

```
factSales
  ├── ORDER_KEY      → orderDim (ORDER_DATE, SHIP_DATE, SHIPMODE_ID → shipModeDim)
  ├── CUSTOMER_KEY   → customerDim (SEGMENT_ID → segmentDim)
  ├── PRODUCT_KEY    → productDim (SUBCATEGORY_ID → subCategoryDim → categoryDim)
  └── GEOGRAPHY_KEY  → geographyDim (CITY → cityDim → stateDim → regionDim → countryDim)
```

### Honest limits to state up-front

- **Transactional only.** No web/mobile events, no clickstream, no inventory, no returns, no supplier/carrier data.
- **Single-country** extract — geographic reach is limited.
- **~23k fact rows** is a teaching/pilot volume, not a production volume — conclusions must be framed as a **pilot on representative shape**, not a full business study.

---

## 4. The problem we need help framing

We are **not** asking the BA team to confirm a pre-baked answer. We're asking them to tell us, **from the data**:

1. Which of the two framings (A or B, or a better third one) is **worth** taking to a 90-day GCP pilot.
2. What the **KPI contract** should look like for that framing (definition, grain, dimensions, guardrails).
3. What the data **cannot** answer today and what we'd need to add later (e.g. events, returns).

---

## 5. What we're asking them to do before / during the workshop

### Pre-read (async, ~1–2 hours)

- [ ] Skim the ERD (`../0. erd.png`) and the dimension/fact tables above.
- [ ] Profile `factSales`: row count, date range via `orderDim.ORDER_DATE`, distributions of `SALES`, `DISCOUNT`, `PROFIT`, share of negative-profit lines.
- [ ] Profile `orderDim`: orders per month, ship-mode mix, ship lead time (`SHIP_DATE − ORDER_DATE`).
- [ ] Profile `customerDim` × `segmentDim`: customers per segment, orders per customer distribution.
- [ ] Profile category / sub-category mix on `factSales`.

### In the workshop (60–90 min)

1. Walk us through what they found in profiling (15 min).
2. Rank candidate **business problems** the data can credibly support (20 min).
3. For the top 1–2 problems, propose **KPI definitions** at the right grain (25 min).
4. Call out **data gaps, quality issues, and risks** (10 min).
5. Agree on the **one problem + KPI set** that goes into the pilot brief (10 min).

### After the workshop

- [ ] Fill in [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md).
- [ ] Flag anything they need from us (sample queries, access, more data) before the next session.

---

## 6. Specific questions we want answered

Copy these into the findings doc and answer each:

**Data shape & quality**
1. What is the actual date range of `orderDim.ORDER_DATE`? Any gaps, duplicates, or out-of-range dates?
2. What % of `factSales` rows have **negative `PROFIT`**? Concentrated in which categories / discount bands?
3. Are `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT` consistent (e.g. `SALES ≈ unit_price × QUANTITY × (1 − DISCOUNT)` within rounding)?
4. Any orphan foreign keys (fact rows pointing to missing dim rows)?
5. Any PII columns in `customerDim` beyond the key? What's the minimum we need for analytics?

**Business framing**
6. Given the data, which matters more right now — **trust in revenue/margin** (Scenario A) or **engagement depth** (Scenario B)? Why?
7. If B, is **distinct categories per order** a defensible engagement proxy, or does it mislead (e.g. due to order-splitting, bundling)?
8. What does the data **not** let us say about engagement, and what would we need to add (events, sessions, returns)?

**KPI contract**
9. Proposed **primary KPI**: name, definition, grain, filters, dimensions we slice by, refresh SLA, owner.
10. Proposed **guardrail KPI** (so we don't optimize the primary into something harmful).
11. What **aggregate fact tables** would make these KPIs cheap to compute on a small MySQL pilot (e.g. monthly × region, monthly × category)?

**Pilot scope**
12. If we had to prove value in **90 days** on GCP with this exact dataset, what's the minimum dashboard + KPI set that would convince the Director of Analytics?

---

## 7. Ground rules

- **One canonical definition per KPI.** If there are two today, the workshop output picks one.
- **Show the SQL.** Every KPI in the findings doc should be expressible against the star schema — point at columns or example queries in `../sql/examples/`.
- **Be explicit about limits.** "This dataset cannot answer X" is a valid and valuable finding.
- **No cloud decisions yet.** Architecture is our job (GCP); the BA team owns the problem + KPI definitions.

---

## 8. Handoff

When the BA team finishes, the output of this step is:

- [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) — their analysis, candidate problems, proposed KPIs, risks.
- Which then feeds [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md) — the agreed, signed-off problem + KPI contract that the GCP architecture and pilot are built against.
