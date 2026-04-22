# Workshop findings — Data Science team response

> **Step 5 of the Week-2 workshop sequence.** The DS team's answers to [`04_DS_WORKSHOP_BRIEF.md`](04_DS_WORKSHOP_BRIEF.md). Runs in parallel to the BA findings in [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) and does **not** re-debate KPI definitions.
>
> Numbers produced by [`../scripts/ds_profile.py`](../scripts/ds_profile.py) → `ds_profile_output.json`. Re-run that script after any CSV refresh.
>
> Downstream: §3 of this doc feeds the committed experiment backlog in [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md).

---

## 0. Meta

| Field | Value |
|-------|-------|
| Workshop date | 2026-04-21 |
| Attendees | Head of Data Science, Sr. DS, MLE, Google Cloud SE |
| Dataset snapshot | same as BA track — `factSales.csv` (23,502 rows), 12 dim CSVs |
| Tooling | Python 3.13 / pandas / numpy (`scripts/ds_profile.py`); no sklearn/statsmodels needed for the profile pass |
| BA findings read? | **Yes** — see [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md). We build on top of the primary KPI "net revenue by month × region × ship mode" with guardrail "% negative-profit lines". |

---

## 1. Time-series shape

### 1.1 Trend

There is a **clear upward trend**, not just noise around a flat baseline.

| Year | SUM(SALES) | YoY Sales % | SUM(PROFIT) | YoY Profit % |
|------|------------|-------------|-------------|--------------|
| 2014 | $1,069,723 | — | $111,609 | — |
| 2015 | $1,192,869 | **+11.5%** | $168,126 | **+50.6%** |
| 2016 | $1,497,900 | **+25.6%** | $186,801 | +11.1% |
| 2017 | $1,773,465 | **+18.4%** | $234,140 | **+25.3%** |

Four consecutive years of positive growth on both sales and profit. A **simple linear trend + seasonality** model has a real structure to fit.

### 1.2 Seasonality

Month-of-year index (100 = annual mean):

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|
| 41.3 | **27.1** | 106.2 | 63.6 | 81.1 | 82.5 | 79.4 | 85.1 | 176.2 | 94.8 | **187.1** | 175.5 |

- **Peak**: November (index 187). **Trough**: February (index 27).
- **Peak/trough ratio ≈ 6.91×.** That's a very strong seasonal signal — a seasonal-naive forecast will already do respectable work.
- September–December form a persistent Q4 peak (holiday / back-to-office). Feb is the consistent low.

### 1.3 Day-of-week effect (⚠ flag)

| Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|-----|-----|-----|-----|-----|-----|-----|
| $980K | $675K | **$206K** | $823K | $1,001K | $872K | $975K |

Wednesday sits at **~21% of the other weekdays**. This is suspicious — either the source system has a Wednesday-specific batch omission or the synthetic dataset has a seed artifact. **Before any daily forecast model, we need to reconcile this with the customer's source system.** It will not affect monthly models.

### 1.4 Forecastability verdict

- Monthly forecasting (1–3 month horizon): **yes, with confidence.** Baseline = seasonal-naive (same month last year + trend adjustment). Target = beat seasonal-naive MAPE by ≥20% using ETS or Prophet.
- Daily forecasting: **no, not yet.** Too few daily observations per region and the Wednesday anomaly needs resolving. Phase 2.
- Sub-category × region × month forecasting: **borderline.** 48 months × 4 regions × 17 sub-categories = 3,264 cells but very sparse in the tail. Group the long tail before modeling.

---

## 2. Drivers — what moves profit

### 2.1 The discount cliff (the headline finding)

| Discount band | Lines | SUM(SALES) | SUM(PROFIT) | Margin % | % neg-profit lines |
|---------------|-------|------------|-------------|----------|--------------------|
| 0% | 11,124 | $2,303,825 | $672,024 | **+29.2%** | **0.0%** |
| 0–10% | 300 | $186,587 | $30,248 | +16.2% | 5.3% |
| 10–20% | 8,980 | $2,247,866 | $273,378 | +12.2% | 13.6% |
| **20–30%** | 516 | $228,831 | **−$24,045** | **−10.5%** | **92.1%** |
| **30–50%** | 740 | $437,567 | **−$93,222** | **−21.3%** | 90.1% |
| **50–70%** | 1,101 | $84,256 | **−$77,258** | **−91.7%** | **100%** |
| **70%+** | 741 | $45,025 | **−$80,448** | **−178.7%** | **100%** |

**This is the single most actionable finding in the dataset.**

- Below 20% discount: profitable, negative-profit rate ≤13.6%.
- **At 20% discount the margin flips from +12% to −10%.** A cliff, not a slope.
- Every line ≥50% discount is negative-profit.
- **70.7% of *all* negative-profit lines come from discount ≥30%.**
- **96.3% of lines with discount ≥30% are negative-profit.**
- **0.56% of lines with discount <20% are negative-profit.**

An OLS of `PROFIT ~ DISCOUNT` gives slope **−$22.67 per +10 pp discount** (intercept $64.55), but the cliff-shape means OLS understates the effect — a piecewise model with a break at ~0.20 fits the data far better.

### 2.2 Correlation matrix

| | SALES | QUANTITY | DISCOUNT | PROFIT | LEAD_DAYS |
|--|--|--|--|--|--|
| SALES | 1.000 | 0.215 | −0.016 | **0.545** | −0.021 |
| QUANTITY | 0.215 | 1.000 | −0.007 | 0.083 | 0.021 |
| DISCOUNT | −0.016 | −0.007 | 1.000 | **−0.216** | 0.006 |
| PROFIT | 0.545 | 0.083 | **−0.216** | 1.000 | −0.016 |
| LEAD_DAYS | −0.021 | 0.021 | 0.006 | −0.016 | 1.000 |

- `PROFIT` tracks `SALES` much more than `QUANTITY` — unit-price mix dominates volume.
- `DISCOUNT ↔ PROFIT` linear correlation is only −0.216, which **understates** the real effect (see cliff in §2.1).
- `LEAD_DAYS` is essentially independent of the financial measures — ship-mode choice does not move margin.

### 2.3 Negative-profit rate conditional on dimensions

**By sub-category** (top 10):

| Sub-category | % neg-profit |
|---|---|
| Tables | **62.5%** |
| Bookcases | **49.0%** |
| Chairs | 40.9% |
| Binders | 35.4% |
| Machines | 29.0% |
| Furnishings | 18.0% |
| Phones | 17.1% |
| Appliances | 16.7% |
| Storage | 16.4% |
| Supplies | 14.9% |

**By region**:

| Region | % neg-profit |
|---|---|
| **Central** | **37.7%** |
| East | 19.8% |
| South | 17.5% |
| **West** | **6.7%** |

Central has **5.7× the West's negative-profit rate**. This explains the BA finding that Central earns 17% of revenue but only 2.6% of profit.

**By ship mode** and **by segment**: 16–19% across all categories — roughly uniform. Ship mode and segment are **not** drivers of the negative-profit signal. Discount and sub-category × region are.

---

## 3. Customer-level

### 3.1 Pareto

| Metric | Value |
|---|---|
| Customers | 793 |
| Top 10% share of sales | **36.0%** |
| Top 20% share of sales | **53.7%** |
| Top 10% share of profit | **60.6%** |
| Customers with **negative lifetime profit** | **151 (19.0%)** |

A clean 80/20-ish revenue Pareto, but the profit Pareto is much sharper: the top 10% drive 60% of profit. And **one in five customers costs the business money** across their full history — a concrete, actionable segment.

### 3.2 RFM snapshot (against 2017-12-30)

| Axis | 25th pct | Median | 75th pct |
|---|---|---|---|
| Recency (days since last order) | 30 | **75** | 183 |
| Frequency (distinct orders) | 5 | **6** | 8 |
| Monetary (lifetime sales) | $2,233 | **$4,640** | $8,521 |

The RFM matrix is well-populated (no empty corners), which means a straightforward 3×3×3 segmentation will give usable cohort buckets for the pilot.

### 3.3 Is a re-order predictor feasible?

- Median customer orders every ~60–75 days with 6 orders over 4 years.
- Transactional-only features (recency, frequency, monetary, segment, region, last sub-category, last discount band) give us maybe 10–15 useful features.
- **Baseline**: "will customer re-order in next 90 days?" → majority-class baseline ≈ 75% accuracy (most do).
- Realistic pilot target: **beat majority class by ≥10 pp on recall for the "will NOT re-order" class** — that's the class we care about (churn risk).

This is a credible but secondary pilot experiment — it is B-track (engagement) and should not crowd out the A-track primary KPI work.

---

## 4. Basket / engagement

| Metric | Value |
|---|---|
| Sub-categories per order — mean | 1.83 |
| Sub-categories per order — median | 1 |
| Sub-categories per order — max | 10 |
| Orders with 1 sub-category | **53.2%** |
| Orders with 3+ sub-categories | 21.2% |
| Orders touching all 3 categories | 6.5% |
| Lines per order — mean | 4.69 |
| Lines per order — max | 60 |

> **DS verdict on Scenario B (engagement):** "distinct sub-categories per order" is a *weak* proxy for catalog exploration. 53% of orders are single-sub-category; the signal is noisy and conflates "large basket" with "cross-category exploration". We would **not** sign a KPI on this without clickstream. This confirms the BA team's call to park B for Phase 2.

---

## 5. Product tail

| Metric | Value |
|---|---|
| Total products | 1,894 |
| Products needed for 80% of sales | **396 (20.9%)** |
| Top-10 products' share of sales | 10.6% |

A mild Pareto — not extreme long-tail. 400 "head" SKUs and a ~1,500-SKU tail. Useful for feature selection: a sub-category × "head/tail SKU" flag is probably a cleaner signal than raw `PRODUCT_KEY`.

---

## 6. Anomalies / data-quality (DS lens)

| Check | Count | Interpretation |
|---|---|---|
| Negative ship-lead days (shipped before ordered) | **0** | Clean |
| Standard Class with lead > 7 days | **0** | Within stated SLA |
| Same Day ship mode with lead > 0 days | **12** | Minor — flag to the BA team; possibly timezone / date-rollover artifacts |
| Top 1% of lines (236 lines) share of total sales | **18.6%** | Heavy tail: a handful of lines dominate revenue totals |
| Wednesday sales suppression | Wed ≈ 21% of other weekdays | **Flag before any daily model** (§1.3) |

The outlier concentration matters for modeling: a mean-squared-error regression will be dominated by those ~236 lines. Use robust losses (Huber / quantile) or log-transform `SALES` when we start modeling.

---

## 7. Answers to the brief's questions

| # | Question | Answer |
|---|---|---|
| 1 | Real trend vs just seasonality? | **Real trend.** Sales +11.5% → +25.6% → +18.4% YoY; profit +50.6% → +11.1% → +25.3% |
| 2 | Month-of-year seasonality strength? | Peak Nov (index 187), trough Feb (27). **Peak/trough ratio ≈ 6.9×**. Q4 (Sep–Dec) is consistently elevated |
| 3 | Forecastable at monthly grain? | Yes. Baseline = seasonal-naive; target = beat baseline MAPE by ≥20% with ETS/Prophet/BQML ARIMA_PLUS |
| 4 | Day-of-week / calendar traps? | Wednesday anomaly (§1.3) must be reconciled before daily models |
| 5 | Profit vs discount — cliff or slope? | **Cliff at ~20% discount.** Margin flips +12% → −10% between the 10–20% and 20–30% bands |
| 6 | Correlations? | `SALES↔PROFIT` +0.55; `DISCOUNT↔PROFIT` −0.22 (understates — use piecewise); `LEAD_DAYS` uncorrelated with everything financial |
| 7 | OLS slope? | −$22.67 per +10 pp discount; non-linear cliff-shape better than linear |
| 8 | Customer Pareto? | Top 10% → 36% of sales, 60.6% of profit |
| 9 | % negative-lifetime-profit customers? | **19.0% (151 of 793)** |
| 10 | RFM segmentation viable? | Yes — see §3.2 quartiles; 3×3×3 grid populated |
| 11 | Re-order predictor credible? | Credible as a secondary pilot; targeting non-reorder recall > majority-class by 10 pp |
| 12 | Catalog-exploration narrative defensible? | **No** — 53% single-sub-cat orders; noisy without events. Park for Phase 2 |
| 13 | Product Pareto? | 20.9% of SKUs → 80% of sales (mild); top-10 products = 10.6% |
| 14 | Ship-lead anomalies? | 0 negative leads; 12 Same-Day with lead > 0 — low-severity flag |
| 15 | Top 1% line share of sales? | 18.6% — use robust losses / log-transform |
| 16 | Pilot vs Phase-2 experiments? | See [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §3 for the ranked backlog |

---

## 8. Recommendation handed back to the SE

> The dataset supports **three credible experiments inside the 90-day pilot**, in priority order:
>
> 1. **Monthly revenue forecast by region** (BigQuery ML `ARIMA_PLUS` or Prophet) — beats seasonal-naive baseline, reinforces the BA primary KPI, gives the Director of Analytics a forward-looking view she does not have today.
> 2. **Discount-policy guardrail classifier** — "will this order line be negative-profit?" — trained on discount, sub-category, region, quantity. The business rule *discount ≥ 30% → 96% likely loss* is already the headline; a model makes it per-line and per-SKU.
> 3. **Unprofitable-customer flag** — label the 19% of customers with lifetime negative profit and predict the flag forward from RFM + segment features.
>
> **Phase 2** (gated on new data landing): event-driven engagement model, customer churn prediction with richer identity resolution, sub-category-level daily forecasting (after Wed anomaly is resolved), and a recommendation model using real basket / browse signals.
>
> For the architecture track ([`../docs/CLOUD_ARCHITECTURE.md`](../docs/CLOUD_ARCHITECTURE.md)): Phase 1 fits comfortably inside BigQuery + BigQuery ML + a thin Looker dashboard — no Vertex AI needed yet. Phase 2 is where Vertex pipelines, a feature store, and online serving become justified.

---

## 9. Next step

Feed the ranked experiment list into [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md) — the committed DS contract the pilot will ship against.
