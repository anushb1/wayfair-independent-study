# Exploration guide — scenario, data, and worked answers

Read **`ROLE_AND_SCOPE.md` first** for who you are (external Google Cloud SE), who the customer is, and **GCP-only** scope.

This document is the **long-form exploration**: assignment prompt, business scenarios, dimension/fact notes, **[A]** answers, GCP service anchors, Cursor role-play, links, and how the **CSV / SQL / scripts** fit together.  
For **commands in order**, use **`STEP_BY_STEP.md`** only.

---

## Assignment prompt (from `Questions`, lines 11–20)

**[A] DECIDING USECASE process:**

1. Understand all the dimension tables  
2. `factSales` is the main fact table; you can add aggregate fact tables. Understand records, per month, per day → **scale**  
3. Artificial constraint: **tiniest VM**, small database → **MySQL** (justify tradeoffs)—in the GCP story this maps to a small **Cloud SQL for MySQL** pilot or local Docker for lab parity  

Then: have Cursor play **client**; **A/B** ideas with the agent.

**Cloud choice for this repo:** **Google Cloud only.** Do not split your main deliverable between clouds—see **`ROLE_AND_SCOPE.md`**.

---

## Your project: you are the Google Cloud Solutions Engineer (external)

**You** work for **Google Cloud**. You are **not** an employee of the fictional retailer. **“Wayfair-style”** names the **customer’s industry** (home e-commerce), not your employer.

Your assignment is to **enact** **pre-sales** and **post-sales** using the CSVs as the **concrete problem**, and to document **one** **Google Cloud** reference path (landing → ETL → MySQL pilot → BigQuery later).

| Phase | What you deliver (examples) |
|--------|---------------------------|
| **Pre-sales** | Discovery notes, **GCP architecture** (diagram + narrative in **`docs/CLOUD_ARCHITECTURE.md`**), **ETL + warehouse path**, security/cost/ops tradeoffs, **pilot plan** (e.g. 90 days), SQL proof against this schema |
| **Post-sales** | **Implementation guardrails**: runbooks, cutover checklist, **handoff** to their engineers or partners, **office hours** / design-review narrative, **success metrics** (SLA, data freshness, query patterns), what you’d verify **week 1 and week 4** after go-live |

The **customer** is *not* you. In role-play (e.g. Cursor), make the **client** a **Director of Analytics**, **IT lead**, or **data platform owner** at the retailer below—they challenge your design; **you** respond as the **Google Cloud SE**.

---

## Business scenario A — migration & trusted analytics (primary)

**Customer (fictional):** A large **home-goods e-commerce** company in the **Wayfair** category (furniture, décor, delivery-heavy orders).  
**Data you have:** The CSVs in this folder are a **proxy** for their **order-line analytics** model—not real corporate data, but the **same logical shape** (star schema).

**Situation:** They are **migrating analytics to the cloud**. Today, teams disagree on **revenue and margin**; reports are rebuilt from spreadsheets; **shipping and geography** views are fragile.

**The problem you solve (tie directly to the files):**

1. **One canonical model** — Unify reporting on **`factSales`** (~**23.5k** line rows) joined to **`orderDim`** (~**5k** orders) for **dates** (`ORDER_DATE`, `SHIP_DATE`) and **`shipModeDim`** for **how** orders ship.  
2. **Trusted measures** — Standardize **definitions** of `SALES`, `PROFIT`, `DISCOUNT`, and `QUANTITY` at **line grain**; document **drill paths** through **`productDim`** → category/subcategory and **`customerDim`** / **`segmentDim`**.  
3. **Geo performance** — Enable consistent **region / state / city** cuts via **`geographyDim`** and related dims (no more one-off filters).  
4. **Scale story** — Argue **pilot** vs **production**: this extract fits **MySQL on a tiny VM** for the assignment; specify **when** aggregates (e.g. monthly-by-region) and **when** a **warehouse** win.  
5. **Risk** — Call out **PII** in **`customerDim`**, **backup/DR**, **IAM**, and **cost** as you would in a real proposal.

**Constraint (from your brief):** Phase 1 assumes the **smallest practical VM** and **MySQL**; your design must still show a **credible path** to object storage + **ETL** + eventual **warehouse** (e.g. **Cloud Storage** → **BigQuery** on GCP).

**Success criteria (for your write-up):** agreed **revenue/profit** definitions, **refresh SLA** (e.g. daily batch), **PII** handling, **90-day pilot** scope, and **post-go-live** checks (freshness, failed-job alerts, who owns on-call).

---

## Business scenario B — engagement KPIs (Wayfair-style, transactional proxy)

Use this for workshops, abstracts, and demos when the prompt asks about **“driving engagement.”** It complements Scenario A (migration/trust).

**Fictional client:** A large **home furnishings e-commerce** retailer (bulky delivery, deep catalog).  
**Stakeholder pain:** **Revenue looks fine** but shopping feels **shallow**—too many **single-category orders**, unclear **repeat behavior by segment**, no shared definition of **“good” engagement** beyond sales.

**Problem (one sentence):** The business needs **repeatable metrics for cross-category discovery and customer depth** so marketing and site teams can prioritize experiences that increase **consideration across the catalog**, not only checkout size.

**KPIs you can justify from *this* data** (order-line grain + `order_dim` + product hierarchy + segments):

| Role | KPI (example) | Why it matters |
|------|-----------------|----------------|
| **Primary — engagement depth** | **Cross-category breadth:** average **distinct product categories per order**, or **% of orders with lines in ≥2 categories** | Proxies “browse and combine” without clickstream |
| **Secondary — behavior over time** | **Orders per customer** (trend by month via `order_dim.order_date`) | Repeat-purchase proxy |
| **Guardrail** | **Profit per order** or **per line** | Engagement vs unprofitable discounting (`discount`, `profit` on `fact_sales`) |
| **Slice dimensions** | `segment_dim`, region/geo, `ship_mode` | Where shallow vs strong cross-category shows up |

**Honest limit:** Real engagement uses **web/mobile events**. This dataset is **transactional only**—say: *“Phase 1: trusted order-line and category metrics; Phase 2: event data for funnel engagement.”*

**Lab tie-in:** After loading data (**`STEP_BY_STEP.md`** Steps 4–5), extend **`sql/examples/`** with queries for categories-per-order or orders-per-customer; Step 7’s **`docs/CLOUD_ARCHITECTURE.md`** can mention a future **event** landing path on GCP.

---

### Do the fields “match” Wayfair (or any big e-comm)?

**Conceptually, yes**—this is the **shape** most retail / e-commerce analytics teams use:

| Your CSV concept | Typical e-commerce / Wayfair-style meaning |
|------------------|---------------------------------------------|
| `factSales` (line grain, `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT`) | **Order line** economics |
| `orderDim` (`ORDER_DATE`, `SHIP_DATE`, ship mode) | **Order lifecycle** and **fulfillment** KPIs |
| `productDim` + category / subcategory | **Catalog hierarchy** |
| `customerDim` + `segmentDim` | **Who** bought and **segment** |
| `geographyDim` + city / state / region / country | **Where** demand and margin show up |

**Literally, no**—the files are a **small, generic teaching star schema**. Real Wayfair-scale systems add suppliers, carriers, returns, web events, inventory, etc. For your story: *“We use this schema as a **proxy** for order-line analytics at a Wayfair-class retailer.”*

---

## What *you* do as the Google Cloud Solutions Engineer (pre-sales + post-sales)

Titles vary (**Customer Engineer**, **Solutions Engineer**, **Solutions Architect**). For **this project**, you cover both sides of the deal **on Google Cloud**:

**Pre-sales (before they commit)**  
1. **Discovery** — What breaks today (trust, speed, cost, skills)? What does “good” look like in 6–12 months?  
2. **Business → architecture** — Map “trusted revenue by geo and ship mode” to **Cloud Storage** landing, **ETL** (e.g. Dataflow / Composer / Workflows), **Cloud SQL for MySQL** pilot, **IAM**, **VPC**, **backup**, **monitoring** (Cloud Monitoring).  
3. **Design & evidence** — Diagrams, written proposal, **risks/mitigations**, optional **workshop / PoC** using this **star schema** (`factSales` + dims, time via **`orderDim`**).  
4. **Work with sales** — They own the relationship; you own **technical credibility** and **feasibility** on **Google Cloud**.  
5. **Honest differentiation** — Why **GCP** fits **batch analytics**, **MySQL / Cloud SQL** pilot constraint, and a **path to BigQuery**—without hand-waving.

**Post-sales (after they sign—or in your story, “implementation phase”)**  
6. **Validate the build** — Does what they built match **data lineage** from sources → staging → **`factSales`** / dims?  
7. **Cutover & hygiene** — Checklists for **migration weekend**, **rollback**, **smoke tests** (e.g. monthly revenue vs legacy).  
8. **Operate** — **Runbooks**, on-call **escalation path**, **alerting** on ETL failures and **SLA** misses.  
9. **Adoption** — Office hours, **office of the CIO**-style Q&A, **BI** connection patterns.  
10. **Expand** — When to add **aggregate facts**, **partitioning**, or move heavy queries to **BigQuery**.

**How you’re judged:** clarity, accuracy, and whether the customer (or grader) **trusts** the plan before and **after** go-live.

**Technical anchor:** One **fact** (`factSales`) + **dimensions**; **time series** = join **`ORDER_KEY`** → **`orderDim`**.

---

## [A] — Worked answers

### 1) Understand all the dimension tables

Dimensions describe **who / what / where / when / how**; facts hold **numeric measures** at a chosen **grain**.

| File | Role | Approx. rows (data) | Keys / notes |
|------|------|---------------------|--------------|
| `categoryDim.csv` | Product category | 3 | Category hierarchy top |
| `subCategoryDim.csv` | Subcategory | 17 | Links toward product |
| `productDim.csv` | Product | ~1,894 | `PRODUCT_ID`, names, `SUBCATEGORY_ID` |
| `customerDim.csv` | Customer | ~793 | `CUSTOMER_KEY` — treat as **PII-sensitive** in design |
| `segmentDim.csv` | Customer segment | 3 | e.g. Consumer / Corporate |
| `geographyDim.csv` | Geo roll-up | ~632 | Links city → state → region |
| `cityDim.csv` | City | ~604 | City attributes |
| `stateDim.csv` | State | ~49 | State / region link |
| `countryDim.csv` | Country | 1 | Country roll-up |
| `regionDim.csv` | Region | 4 | Region labels |
| `orderDim.csv` | Order header | ~5,009 | **`ORDER_DATE`**, **`SHIP_DATE`**, `SHIPMODE_ID` — **time** lives here |
| `shipModeDim.csv` | Ship mode | 4 | How order shipped |

**Join picture (logical):**  
`factSales` → `ORDER_KEY` → `orderDim` (dates), `CUSTOMER_KEY` → `customerDim`, `PRODUCT_KEY` → `productDim`, `GEOGRAPHY_KEY` → `geographyDim`, etc.

---

### 2) Fact table — `factSales` and scale

**Grain (one row per):** line-level sale (each row is a sale line tied to an order, customer, product, geography).

**Columns (from file):** `SALES_KEY`, `ORDER_KEY`, `CUSTOMER_KEY`, `PRODUCT_KEY`, `GEOGRAPHY_KEY`, `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT`.

**Scale (this extract):** ~**23,502** fact rows; ~**5,009** orders. Small enough for MySQL on a tiny VM for **dev/pilot**; still big enough to practice **aggregations** and **indexing**.

**Per day / per month analysis:**  
There is **no order date on the fact row**—join `factSales.ORDER_KEY` → `orderDim.ORDER_KEY` and use `ORDER_DATE` (or `SHIP_DATE` for fulfillment analytics). Group by `DATE_FORMAT(ORDER_DATE,'%Y-%m')` or by day for daily series.

**Aggregate fact tables (examples you can propose):**

| Aggregate | Grain | Measures (examples) |
|-----------|--------|---------------------|
| `fact_sales_monthly_geo` | Month × geography | `SUM(SALES)`, `SUM(PROFIT)`, `SUM(QUANTITY)` |
| `fact_sales_monthly_product` | Month × product (or category) | Same |
| `fact_sales_daily_region` | Day × region | Same, for dashboards |

**Why aggregates:** faster dashboards, smaller scans, clearer **semantic layer** for BI—classic warehouse pattern.

---

### 3) Tiniest VM + MySQL — what to say in your design

**Why MySQL fits the assignment:** cheap, ubiquitous, easy hiring/ops, fine for **pilot** volumes and star-schema SQL.

**Risks at small scale:** heavy **ad hoc** scans on raw fact without aggregates; **backup/HA** minimal on one VM; **concurrent BI users** can saturate CPU/IOPS.

**Engineering moves that still “count” on small MySQL:**

- Primary keys on dims; **indexes** on all fact FKs + consider monthly **summary tables**  
- **Batch ETL** (nightly) vs streaming for pilot  
- **No PII in logs**; least-privilege DB users for BI vs ETL  
- **Exit ramp:** land files in **Cloud Storage**, ETL to **BigQuery** when latency or concurrency hurts

**Rough sizing (order of magnitude, not a quote):** ~23k fact rows + low thousands of dim rows → **fits comfortably** in a **1–2 vCPU, 2–4 GB RAM** MySQL for lab/pilot if queries are bounded (aggregates + indexes).

---

## Google Cloud — services to anchor your architecture (this repo)

Use **one** consistent **Google Cloud** story in **`docs/CLOUD_ARCHITECTURE.md`**:

| Layer | Google Cloud |
|--------|-----------------------------------------------------|
| **Landing** | Cloud Storage bucket(s); optional Dataplex for governance |
| **Pilot OLTP / star schema** | Cloud SQL for MySQL (maps to local Docker MySQL in the lab) |
| **ETL / orchestration** | Dataflow, Cloud Composer, or Workflows for batch |
| **Warehouse (later)** | BigQuery marts fed from cleaned fact/dim loads |
| **BI** | Looker, Looker Studio, or partner tools on BigQuery |
| **Identity & security** | IAM, VPC Service Controls (as appropriate), CMEK where required |

---

## Cursor as “client” + A/B testing (practical)

**You** = **Google Cloud** Solutions Engineer. **Cursor** = the customer.

**Client mode — system prompt idea (paste in chat):**  
“You are the **Director of Data Platform** (not the solutions engineer) at a large home-goods e-commerce company, Wayfair-scale. I am the **Google Cloud Solutions Engineer** presenting a **GCP** design. Push back on my architecture. Ask for proof: backup, security, cost, and what happens **after** go-live. Only accept a **phased plan** with a **90-day pilot** and clear **post-sales** handoff.”

**A/B two designs:**  
- **A:** MySQL-only pilot on a single VM; batch ETL from CSV / Cloud Storage.  
- **B:** Same pilot + **one** aggregate mart + **Cloud Storage** landing.  

Ask the agent which fails first under load and **why**.

---

## Link library (GCP-first for this project)

**Star schema / modeling**

- [Kimball dimensional modeling](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) (conceptual reference; book hub)  
- [Star schema vs snowflake (Microsoft Learn)](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)  

**Google Cloud — pilot DB & analytics**

- [Cloud SQL for MySQL](https://cloud.google.com/sql/docs/mysql)  
- [Cloud Storage](https://cloud.google.com/storage/docs)  
- [Dataflow](https://cloud.google.com/dataflow/docs)  
- [Cloud Composer](https://cloud.google.com/composer/docs)  
- [BigQuery](https://cloud.google.com/bigquery/docs)  
- [Looker / Looker Studio](https://cloud.google.com/looker) (as needed for BI narrative)  

**Security / foundations**

- [Google Cloud security foundations](https://cloud.google.com/architecture/security-foundations)  
- [IAM overview](https://cloud.google.com/iam/docs/overview)  

**Cost**

- [Google Cloud Pricing Calculator](https://cloud.google.com/products/calculator)  

---

## Data cleaning, SQL layout, and scripts

**Source CSVs** are treated as **raw** extracts. The cleaning script validates foreign keys, normalizes dates on `orderDim`, strips whitespace, drops duplicate `SALES_KEY` rows if any, and writes **clean** copies.

```bash
cd independent-study   # or full path to this folder
python3 scripts/clean_and_build_fact.py
```

| Output | Purpose |
|--------|--------|
| `data/clean/*.csv` | Cleaned dimensions + **`fact_sales.csv`** (validated line-level fact) |
| `data/reports/clean_report.json` | Row counts and validation stats |

**MySQL star schema & enriched analytics view**

| File | Purpose |
|------|--------|
| `sql/01_schema_mysql.sql` | `CREATE TABLE` for all dimensions + **`fact_sales`** (PK/FK + indexes) |
| `sql/02_enriched_fact_view.sql` | **`v_fact_sales_enriched`** — joins fact to order, customer, product, geo hierarchy, ship mode |
| `sql/03_aggregate_monthly_region.sql` | **Aggregate fact** `fact_sales_monthly_region` (month × region) |
| `sql/examples/*.sql` | Sample analytics queries (revenue by month, region, ship mode) |
| `docker-compose.yml` | Local **MySQL 8** on port **3307** |
| `scripts/load_mysql.py` | Drop/recreate tables, load `data/clean/`, apply view + aggregate |
| `scripts/run_sql.sh` | Run any `.sql` file against Docker MySQL |

**Automated load:** `python3 scripts/load_mysql.py` (with Docker running) applies DDL, loads rows in FK order, then creates the view and aggregate table. For **Cloud SQL for MySQL**, use the same SQL files and your ETL tool.

---

## Files in this folder (reference)

| File / path | Purpose |
|-------------|--------|
| `Questions` | Original assignment notes |
| `ROLE_AND_SCOPE.md` | Who you are / customer / GCP scope |
| `EXPLORATION.md` | This file — scenario, [A], links, data reference |
| `STEP_BY_STEP.md` | Ordered lab commands only |
| `README.md` | Short overview + doc map |
| `*.csv` | Raw dimension + fact extracts |
| `0. erd.png` | ERD diagram (if present) |
| `scripts/clean_and_build_fact.py` | Clean data + build **`fact_sales.csv`** |
| `data/clean/` | Cleaned CSVs (regenerate with script) |
| `sql/` | MySQL DDL + enriched view |
| `docs/CLOUD_ARCHITECTURE.md` | Your **Google Cloud** architecture write-up (template) |
| `GITHUB_SETUP.md` | Create repo & `git push` steps |

---

## Next steps

1. Push this folder to its **own** GitHub repo — follow **`GITHUB_SETUP.md`**.  
2. Run **`python3 scripts/clean_and_build_fact.py`** after updating raw CSVs.  
3. Follow **`STEP_BY_STEP.md`** for the local lab; load **`data/clean/`** into **Cloud SQL for MySQL** (pilot) using **`sql/01_schema_mysql.sql`**, then **`02_enriched_fact_view.sql`**, when you write the cloud story.  
4. Paste **scenario + [A]** insights into **`docs/CLOUD_ARCHITECTURE.md`** or your course doc.

**`docs/CLOUD_ARCHITECTURE.md`** should be one **end-to-end GCP** diagram in narrative form (VPC / network, Cloud Storage, ETL, Cloud SQL MySQL pilot, BigQuery path) aligned to this dataset.
