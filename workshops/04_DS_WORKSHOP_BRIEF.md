# Workshop brief — Data Science team

> **Step 4 of the Week-2 workshop sequence.** This is the document **you (the Google Cloud Solutions Engineer)** send to the customer's **Data Science team** **before** their working session. It runs in parallel to the BA track ([`01_BA_WORKSHOP_BRIEF.md`](01_BA_WORKSHOP_BRIEF.md) → [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) → [`03_PROBLEM_AND_KPIS.md`](03_PROBLEM_AND_KPIS.md)).
>
> The BA track asks **"what are the trusted numbers and the business problem?"**. The DS track asks a different question: **"what does this data let us predict, forecast, or explain, and what experiments are worth running in the 90-day pilot?"**
>
> Expected output of this step: the DS team returns [`05_DS_WORKSHOP_FINDINGS.md`](05_DS_WORKSHOP_FINDINGS.md) filled in; the signed-off experiment backlog goes into [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md).

---

## 1. Who is meeting and why

| | |
|--|--|
| **From (us)** | Google Cloud Solutions Engineer — pre-sales |
| **To (them)** | Customer's Data Science team (Head of Data Science, senior DS, MLE) |
| **Goal of the workshop** | Turn the same retail star-schema dataset into a **ranked, falsifiable ML / statistical hypothesis backlog** we can partly execute in the 90-day GCP pilot and partly scope for Phase 2. |
| **Duration** | 60–90 min working session, preceded by ~2 hours of profiling on their side. |
| **Deliverable from them** | [`05_DS_WORKSHOP_FINDINGS.md`](05_DS_WORKSHOP_FINDINGS.md) filled in, plus a ranked experiment list that becomes §3 of [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md). |

---

## 2. What the DS track owns (vs the BA track)

| Question | Owner |
|----------|-------|
| What is the KPI and its definition? | **BA** ([`02`](02_BA_WORKSHOP_FINDINGS.md) / [`03`](03_PROBLEM_AND_KPIS.md)) |
| How do teams agree on it and refresh it? | **BA** |
| What **drivers** move the KPI, and can we **forecast** it? | **DS** |
| Which rows / customers / products are **anomalies** worth flagging? | **DS** |
| What **experiments** (A/B, policy changes) would be worth running once the pilot data lands in BigQuery? | **DS** |
| What **model serving** surface does Phase 2 need (batch scoring, Vertex endpoint, feature store)? | **DS + SE (architecture)** |

The DS team should **read the BA findings first** so we are not re-debating definitions. The primary KPI is locked at "net revenue by month × region × ship mode" with a guardrail on % negative-profit lines — DS builds **on top of** that.

---

## 3. The dataset (same snapshot as the BA track)

Same CSVs, same ERD (`../0. erd.png`). For convenience the script [`../scripts/ds_profile.py`](../scripts/ds_profile.py) writes DS-shaped stats to `ds_profile_output.json` — run it first and work from those numbers. Reference the BA profile in [`02_BA_WORKSHOP_FINDINGS.md`](02_BA_WORKSHOP_FINDINGS.md) for the data-quality pass; **do not repeat it**.

### Honest limits to state up-front

- **No clickstream / events / sessions.** Everything below is transactional-only.
- **No returns, refunds, inventory, or carrier telemetry.**
- **Single-country** US extract.
- **~23K fact rows over 4 years.** Enough for time-series modeling at monthly grain and light customer-level modeling, **not** enough for a serious deep-learning or fine-grained daily forecast at region × sub-category grain.

---

## 4. The DS questions we want pressure-tested

We want the DS team to answer these from the profile, not from intuition.

### 4.1 Time-series / forecasting
1. Is there a **real trend** in monthly revenue across 2014–2017, or only seasonality? What's YoY growth by year?
2. How strong is **month-of-year seasonality**? What's the peak/trough ratio and which months are the peaks?
3. Is the monthly series **forecastable** with a simple model (seasonal-naive, ETS, Prophet) at an acceptable error? What would "acceptable" mean?
4. Are there **day-of-week** or **calendar** effects that would trip up a naïve model?

### 4.2 Driver analysis (what moves profit?)
5. How does **profit depend on discount**? Report the rate of negative-profit lines in each discount band. Is there a discount cliff?
6. What's the **correlation matrix** among `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT`, and ship `LEAD_DAYS`? Anything surprising?
7. If we fit a simple regression of `PROFIT` on `DISCOUNT` (line grain), what's the slope per +10 pp of discount? Is the relationship linear or cliff-shaped?

### 4.3 Customer-level modeling
8. What does the **customer Pareto** look like (top 10% / top 20% share of sales and profit)?
9. What % of customers have **negative lifetime profit**?
10. Compute a lightweight **RFM** summary (recency, frequency, monetary): quartiles for each axis. Does the data support a useful segmentation?
11. Could we predict **who will re-order in the next N days** at acceptable lift, given only transactional features?

### 4.4 Product / basket
12. What % of orders touch only **one sub-category** vs 3+? Is the "catalog exploration" narrative (Scenario B) defensible as a *measurable* KPI, or is it too noisy without events?
13. What's the **product Pareto** — what fraction of SKUs drives 80% of revenue?

### 4.5 Anomalies & data-quality (DS perspective)
14. Any **negative ship-lead times** (ship before order) or **Same-Day** orders with lead > 0? How many?
15. What fraction of total sales comes from the **top 1% of line-items**? Do those outliers need special handling in any model we build?

### 4.6 What should the pilot actually *ship*?
16. Pick **2–3 experiments** from §4.1–4.5 that we can **credibly execute inside the 90-day pilot** on BigQuery (+ Vertex AI or BigQuery ML), and **2–3 more** that are Phase 2. For each, give: hypothesis, success metric, required features, modeling approach, rough effort.

---

## 5. Ground rules

- **Falsifiability.** Every hypothesis needs a **pass/fail metric**, not a vague "understand".
- **Baseline first.** For any model, name the naïve baseline (seasonal-naive, "always predict majority class", "last month's value") and beat it before we justify anything fancier.
- **No cloud lock-in in the hypothesis itself.** Say *what* we need to predict; the *where* (BigQuery ML, Vertex AI, Dataflow) is the architecture track.
- **Respect the BA guardrail.** Any model we propose must not hide the negative-profit signal the BA team just surfaced — it should **amplify** it.

---

## 6. What the DS team returns

- [`05_DS_WORKSHOP_FINDINGS.md`](05_DS_WORKSHOP_FINDINGS.md) — full findings with numbers.
- Agreed experiment backlog → [`06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §3.
- A list of features they'd want in a **feature store** for Phase 2 (the SE uses this to justify the GCP architecture in [`../docs/CLOUD_ARCHITECTURE.md`](../docs/CLOUD_ARCHITECTURE.md)).
