# Google Cloud architecture — 90-day pilot + path to Phase 2

> **Step 7 of the Week-2 workshop sequence.** This document is the Solutions Engineer's answer to the workshops:
>
> - BA workshop → [`../workshops/02_BA_WORKSHOP_FINDINGS.md`](../workshops/02_BA_WORKSHOP_FINDINGS.md) and signed-off contract [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md).
> - DS workshop → [`../workshops/05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) and experiment backlog [`../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md).
>
> Scope locked in [`../ROLE_AND_SCOPE.md`](../ROLE_AND_SCOPE.md): **external Google Cloud Solutions Engineer**, fictional home-furnishings e-commerce customer, **GCP-only**, **Cloud SQL for MySQL for the pilot** with **BigQuery as the credible Phase-2 warehouse**.
>
> This doc is the thing you present after the pitch deck ([`PITCH_DECK.md`](PITCH_DECK.md)). Every architectural choice below cites the workshop finding that forces it.

---

## 1. One-page summary

| | |
|--|--|
| **You** | Google Cloud Solutions Engineer (external, pre-sales + post-sales) |
| **Customer** | Fictional Wayfair-class home-furnishings retailer (US, ~23K order lines over 4 years in the pilot snapshot) |
| **Pilot primary KPI** | *Trusted net revenue by month × region × ship mode* — see [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md) §3.1 |
| **Pilot guardrail** | *% negative-profit order lines* (baseline 17.95%, discount-cliff at ≥20%) — 03 §3.2 |
| **Pilot workload** | Daily batch analytics + three ML experiments (E1 forecast, E2 discount classifier, E3 unprofitable-customer flag) — [`../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §3 |
| **Pilot database** | **Cloud SQL for MySQL** — hosts star schema, serves BA KPI + guardrail via aggregate tables |
| **Pilot analytics / ML** | Thin **BigQuery** dataset exported nightly from Cloud SQL; BQML for E1–E3 |
| **Pilot BI** | **Looker** — one dashboard, five tiles |
| **Non-goals (pilot)** | Real-time personalization, sub-second global BI, Vertex AI endpoints, Pub/Sub streams, multi-region BQ, feature store. All Phase 2 and each has a named data gap |

---

## 2. Reference architecture (Phase 1, 90 days)

```mermaid
flowchart LR
  subgraph SRC["Source (customer)"]
    OLTP[(Order-of-record CSVs)]
  end

  subgraph GCP["Google Cloud"]
    subgraph ING["Ingest & landing"]
      GCS[("Cloud Storage\nraw/YYYY/MM/DD/")]
    end

    subgraph PILOT["Pilot OLTP mirror"]
      CSQL[("Cloud SQL for MySQL\nstar schema + aggregates")]
    end

    subgraph WH["Analytics & ML"]
      BQ_RAW[("BigQuery: raw_mirror\n(1:1 of Cloud SQL)")]
      BQ_CUR[("BigQuery: curated\nenriched view + marts")]
      BQ_ML[("BigQuery ML\nE1 forecast · E2 classifier · E3 cust flag")]
    end

    subgraph BI["Presentation"]
      LOOK[Looker dashboard]
    end

    subgraph OPS["Observability & governance"]
      MON[Cloud Monitoring + Logging]
      IAM[IAM + column policy tags]
    end
  end

  OLTP -->|SFTP or API, daily| GCS
  GCS -->|Dataflow templated job| CSQL
  CSQL -->|federated query / scheduled export| BQ_RAW
  BQ_RAW --> BQ_CUR --> BQ_ML --> BQ_CUR
  BQ_CUR --> LOOK
  CSQL --> LOOK

  IAM -. governs .- CSQL
  IAM -. governs .- BQ_CUR
  MON -. SLAs / alerts .- CSQL
  MON -. guardrail alerts .- LOOK
```

### 2.1 What each block does and *why*

| # | Block | What it does | Forced by |
|---|---|---|---|
| 1 | **Cloud Storage** (`raw/YYYY/MM/DD/*.csv`) | Immutable landing for every daily batch of source CSVs. Versioning on. | BA 03 §3.1 refresh SLA (<24h); role-and-scope pilot-DB choice |
| 2 | **Dataflow** (templated batch) | Idempotent CSV → Cloud SQL load; runs nightly. | Stated pilot volume is small (~23K rows baseline, ~10K new rows/month expected) → templated batch over streaming |
| 3 | **Cloud SQL for MySQL** | Authoritative star schema during the pilot; materialises three aggregate tables: `fact_sales_monthly_region`, `fact_sales_monthly_category`, `fact_sales_monthly_customer_segment` | BA 02 §3.4; scope doc locks MySQL as the pilot DB |
| 4 | **BigQuery raw_mirror** | 1:1 copy of Cloud SQL via scheduled `EXPORT DATA` or federated queries. The DS experiments can't run on MySQL — BQML is why BQ is in Phase 1 at all | DS 06 §3 — E1 ARIMA_PLUS and E2 BOOSTED_TREE are BQML-only |
| 5 | **BigQuery curated** | `v_fact_sales_enriched` (already scaffolded in [`../sql/02_enriched_fact_view.sql`](../sql/02_enriched_fact_view.sql), re-implemented in BQ), plus monthly marts that Looker reads | BA 03 §3.1 slice dimensions |
| 6 | **BigQuery ML** | Trains and batch-scores E1, E2, E3; writes outputs back to curated dataset | DS 06 §3 |
| 7 | **Looker** | One dashboard: KPI tile, guardrail tile, forecast tile, Central-region callout, top-loss-SKU callout | BA 03 §4 success criteria |
| 8 | **IAM + column policy tags** | `CUSTOMER_NAME` masked except for named operational role | BA 02 §4.3 PII risk |
| 9 | **Cloud Monitoring + Logging** | SLA alerts on the daily batch; guardrail KPI alert (>2pp rise week-over-week); weekly DS data-quality report (DS E4) | DS 06 §3 E4 |

### 2.2 What is deliberately *not* in Phase 1

| Not built | Why we're saying no | When it becomes justified |
|---|---|---|
| Vertex AI endpoints / online serving | Every pilot model is batch-scored nightly; no real-time decisioning in scope | Phase 2 event-driven or checkout-time scoring |
| Vertex AI Feature Store | ≤15 features, all derivable in SQL | When E1/E2/E3 grow into 50+ features or cross-team reuse |
| Pub/Sub + Dataflow streaming | No events in the source system | GA4 export lands (P2-a) |
| BigQuery slot reservations | On-demand pricing easily covers the pilot volume | Sustained daily spend > reservation break-even |
| Cloud Composer (Airflow) | One Dataflow job + one scheduled BQ export does not need an orchestrator | 3+ interdependent DAGs (≈ Phase 2) |
| Multi-region BigQuery | Single-country US dataset | Phase-2 multi-country extract |
| Dataplex mesh | One domain, one owner in Phase 1 | Multi-domain governance in Phase 2 |
| CMEK | Pilot runs on Google-managed keys; CMEK optional add-on | Customer compliance mandate |

Each "no" is defensible because the workshop finding that would justify the "yes" is explicitly absent.

---

## 3. Data flow (step-by-step)

### 3.1 Nightly batch

```
02:00  Customer SFTP drop into Cloud Storage bucket      (raw/YYYY/MM/DD/)
02:15  Dataflow templated job:
         - validates schema against ../sql/01_schema_mysql.sql
         - writes to Cloud SQL staging tables (_stg_*)
         - atomically swaps _stg_* → live tables (MERGE on SALES_KEY)
         - refreshes 3 aggregate tables (../sql/04/05/06_*.sql)
03:00  Scheduled BQ export:
         - EXPORT DATA from Cloud SQL → BigQuery raw_mirror
         - curated views + marts rebuild (CREATE OR REPLACE)
03:30  BQML batch scoring:
         - E1 ARIMA_PLUS predict → forecast_monthly_region
         - E2 BOOSTED_TREE predict → line_loss_risk
         - E3 LOGISTIC_REG predict → customer_loss_flag
04:00  Looker cache warm; dashboard ready by 05:00 SLA
```

### 3.2 Failure modes and what triggers an alert

| Failure | Detection | Alert | Owner |
|---|---|---|---|
| GCS drop missing at 02:30 | Cloud Scheduler + Monitoring | Page | Data Platform lead |
| Dataflow job fails / row count drop >20% vs 7-day median | Monitoring custom metric | Page | Data Platform lead |
| Aggregate table row-count or sum delta > 5% vs snapshot | BQ scheduled query | Email | Sr. BA |
| Guardrail KPI rises >2pp week-over-week | Looker alert on `line_loss_risk` | Email | Director of Analytics + Data Platform lead |
| Model MAPE regression > 10% | Weekly BQML `ML.EVALUATE` job | Email | Sr. DS |

---

## 4. Security & governance

| Control | Implementation | Forced by |
|---|---|---|
| Encryption at rest | Google-managed keys by default; CMEK available on request | Standard GCP baseline |
| Encryption in transit | TLS everywhere; private IP on Cloud SQL via VPC | Pilot perimeter |
| Identity | Google Workspace / Cloud Identity; no local MySQL accounts for humans | Least-privilege principle |
| IAM roles | `roles/cloudsql.client` for ETL SA; `roles/bigquery.dataViewer` for analysts; admin group separated | Scope doc §Security |
| Column-level masking | Policy tag on `customerDim.CUSTOMER_NAME` — only `customer_ops@` role can see the raw value | BA 02 §4.3 (PII risk) |
| Audit | Cloud Audit Logs → BigQuery sink, 400-day retention | Pre-sales standard |
| Network | Cloud SQL on private IP inside a shared VPC; access via Cloud IAP or bastion, no public IP | Scope doc §Networking |
| Secrets | Secret Manager for DB credentials; no long-lived keys on machines | Standard |

---

## 5. Cost envelope (rough, pilot month)

Figures are order-of-magnitude for the 90-day pilot at stated volume (~23K rows baseline + ~10K new rows/month expected). Numbers are USD, list pricing, single-region `us-central1`.

| Line item | Assumption | Est. monthly cost |
|---|---|---|
| Cloud Storage | 10 GB, standard, daily drops | ~$0.25 |
| Dataflow (batch) | 1 job/night × 30, small worker, ~15 min | ~$15 |
| Cloud SQL for MySQL | `db-custom-2-7680` (2 vCPU, 7.5 GB), 50 GB SSD, no HA in pilot | ~$150 |
| BigQuery storage | <5 GB | ~$0.10 |
| BigQuery on-demand query | ~1 TB scanned/month (generous) | ~$5 |
| BigQuery ML training/prediction | ARIMA_PLUS + BOOSTED_TREE + LOGISTIC_REG, monthly retrain | ~$10 |
| Cloud Monitoring + Logging | Stay within free tier | ~$0 |
| Looker (embedded / Core) | One instance, 5 users | depends on contract — flag for commercial |
| **Total (ex-Looker)** | | **≈ $180 / month** |

At this envelope the cost case for the pilot is trivial; the conversation is about **speed-to-value**, not cloud spend. (Post-pilot, if BQ becomes primary, $180/month isn't the right upper bound — see §7.)

---

## 6. Pilot timeline (90 days)

| Week | Milestone | Artifact |
|------|---|---|
| 1 | Cloud project, VPC, Cloud SQL provisioned; GCS bucket live; IAM roles defined | Terraform module (or gcloud script) checked into repo |
| 2 | Star schema loaded into Cloud SQL from `data/clean/`; aggregates built | `sql/04_…` `sql/05_…` `sql/06_…` green on Cloud SQL |
| 3 | Dataflow nightly batch live; first end-to-end dry run | Green Dataflow job, monitoring dashboard |
| 4 | BigQuery raw_mirror + curated layer wired; Looker connected | First draft of Looker dashboard |
| 5 | **Mid-pilot review #1** — BA KPI tile + guardrail tile live | Director-of-Analytics demo (§1 of [`PITCH_DECK.md`](PITCH_DECK.md)) |
| 6 | E2 (discount classifier) trained on BQML, batch scoring wired | `sql/bqml/02_classifier_boosted_tree.sql` green |
| 7 | E1 (monthly forecast) trained on BQML; forecast tile added to Looker | `sql/bqml/01_forecast_arima_plus.sql` green |
| 8 | **Mid-pilot review #2** — forecast + discount classifier visible | Updated demo |
| 9 | E3 (customer loss flag) trained; monthly refresh scheduled | `sql/bqml/03_customer_loss_flag.sql` green |
| 10 | Data-quality watcher (E4) weekly report live | Weekly email sample |
| 11 | Cutover drill — simulated 24h outage, restore from GCS + BQ snapshot | Runbook red-team notes |
| 12 | **Pilot sign-off review** — success criteria in 03 §4 and 06 §5 checked | Final demo + Phase-2 pitch |

### Success gates (all must be green at week 12)

- [ ] BA primary KPI reconciles to legacy spreadsheet within ±1% for the last full month — BA 03 §4.
- [ ] Daily batch meets <24h SLA for 20 consecutive business days — BA 03 §4.
- [ ] Guardrail alert wired with named on-call — BA 03 §4.
- [ ] E1 beats seasonal-naive MAPE by ≥20% on 6-month holdout — DS 06 §5.
- [ ] E2 beats single-rule baseline by ≥5pp AUC-PR — DS 06 §5.
- [ ] E3 beats "stay-the-same" recall by ≥10pp — DS 06 §5.
- [ ] PII policy tag enforced; CUSTOMER_NAME masked for analyst role — BA 02 §4.3.
- [ ] Restore drill documented in `docs/RUNBOOK.md` — post-sales.

---

## 7. Phase 2 — the upsell narrative

Phase 2 is **not** "more GCP". It's **more data**, which then pulls new GCP surface with it. Each item below is bound to a concrete data gap from the DS and BA findings.

| Phase-2 capability | Blocking data gap | GCP components it then justifies |
|---|---|---|
| True engagement / Scenario B | GA4 export (events, sessions, cart) | Pub/Sub → Dataflow streaming → BQ; Dataform for session rebuild |
| Returns & cancellation risk model | Returns feed from OMS | CDC (Datastream) → BQ; BQML classifier |
| Product recommender | Basket + browse events | Vertex AI pipelines + Feature Store + Vertex Matching Engine |
| Identity-resolved churn | Customer-identity graph across web / email / in-store | Dataplex + BQ entity-resolution; Vertex AI |
| Sub-cat × daily revenue forecast | Wed anomaly resolved + higher volume | BQML ARIMA at scale; BI Engine for speed |
| Online discount-decisioning at checkout | Integration with pricing / checkout service | Vertex AI online endpoint + Apigee |
| Warehouse elevation | Cloud SQL retires as authoritative; BQ becomes primary | Slot reservations, Looker at scale, BQ multi-region |

### Phase 2 cost posture

When BQ becomes primary and event feeds land, the envelope moves from ~$180/month to slot reservations + streaming + Vertex inference. That's the **commercial conversation** the pilot unlocks.

---

## 8. Post-sales runbook (what week 1 & week 4 look like)

Lives in `docs/RUNBOOK.md` (to be written once the pilot signs — leave a pointer here).

- **Week 1 after go-live**: daily 09:00 check-in on batch job; reconcile BA KPI vs legacy spreadsheet daily for the first 5 business days; on-call rotation named.
- **Week 4 after go-live**: monthly refresh of BQML models; first monthly business review with Director of Analytics using the Looker dashboard; Phase-2 scoping conversation opened.

---

## 9. Traceability

Every section of this doc must cite a workshop finding. If it doesn't, it's scope creep.

| This doc | Sourced from |
|---|---|
| §1 KPI lines | [`../workshops/03_PROBLEM_AND_KPIS.md`](../workshops/03_PROBLEM_AND_KPIS.md) §3 |
| §2 architecture blocks | [`../workshops/02_BA_WORKSHOP_FINDINGS.md`](../workshops/02_BA_WORKSHOP_FINDINGS.md) §3.4 + [`../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §3 |
| §2.2 "what's not in Phase 1" | [`../workshops/06_…`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §2 scope guardrails |
| §3 data-flow | [`../workshops/03_…`](../workshops/03_PROBLEM_AND_KPIS.md) §3.1 refresh SLA |
| §4 security | [`../workshops/02_…`](../workshops/02_BA_WORKSHOP_FINDINGS.md) §4.3 PII risk |
| §6 timeline gates | [`../workshops/03_…`](../workshops/03_PROBLEM_AND_KPIS.md) §4 + [`../workshops/06_…`](../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md) §5 |
| §7 Phase 2 | [`../workshops/05_DS_WORKSHOP_FINDINGS.md`](../workshops/05_DS_WORKSHOP_FINDINGS.md) §8 and 06 §3 Phase-2 block |
