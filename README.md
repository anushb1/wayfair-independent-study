# Independent study — exploration guide

This folder bundles **Questions**, the **dataset** (CSV star schema), and **`0. erd.png`** (ERD, if present). Use this README as: **your role** (Solutions Engineer, pre- + post-sales), the **data-grounded scenario**, answers for **[A] / [B]**, and a **link library**.

---

## Your prompt (from `Questions`, lines 11–20)

**[A] DECIDING USECASE process:**

1. Understand all the dimension tables  
2. `factSales` is the main fact table; you can add aggregate fact tables. Understand records, per month, per day → **scale**  
3. Artificial constraint: **tiniest VM**, small database → **MySQL** (justify tradeoffs)  

Then: have Cursor play **client**; **A/B** ideas with the agent.

**[B]** Decide **AWS or Google** for your story and **get it going**.

---

## Your project: you are the Solutions Engineer

**You** play the **Solutions Engineer** at a cloud provider (AWS, Google Cloud, or Azure). Your assignment is to **enact that role** across **pre-sales** and **post-sales**, using the CSVs as the **concrete problem**.

| Phase | What you deliver (examples) |
|--------|---------------------------|
| **Pre-sales** | Discovery notes, **architecture** (diagram + narrative), **ETL + warehouse path**, security/cost/ops tradeoffs, **pilot plan** (e.g. 90 days), maybe a short **PoC** story or SQL against this schema |
| **Post-sales** | **Implementation guardrails**: runbooks, cutover checklist, **handoff** to their engineers or partners, **office hours** / design-review narrative, **success metrics** (SLA, data freshness, query patterns), what you’d verify **week 1 and week 4** after go-live |

The **customer** is *not* you. In role-play (e.g. Cursor), make the **client** a **Director of Analytics**, **IT lead**, or **data platform owner** at the retailer below—they challenge your design; **you** respond as the SE.

---

## Scenario + problem statement (Wayfair-style, grounded in *this* data)

**Customer (fictional):** A large **home-goods e-commerce** company in the **Wayfair** category (furniture, décor, delivery-heavy orders).  
**Data you have:** The CSVs in this folder are a **proxy** for their **order-line analytics** model—not real corporate data, but the **same logical shape** (star schema).

**Situation:** They are **migrating analytics to the cloud**. Today, teams disagree on **revenue and margin**; reports are rebuilt from spreadsheets; **shipping and geography** views are fragile.

**The problem you solve (tie directly to the files):**

1. **One canonical model** — Unify reporting on **`factSales`** (~**23.5k** line rows) joined to **`orderDim`** (~**5k** orders) for **dates** (`ORDER_DATE`, `SHIP_DATE`) and **`shipModeDim`** for **how** orders ship.  
2. **Trusted measures** — Standardize **definitions** of `SALES`, `PROFIT`, `DISCOUNT`, and `QUANTITY` at **line grain**; document **drill paths** through **`productDim`** → category/subcategory and **`customerDim`** / **`segmentDim`**.  
3. **Geo performance** — Enable consistent **region / state / city** cuts via **`geographyDim`** and related dims (no more one-off filters).  
4. **Scale story** — Argue **pilot** vs **production**: this extract fits **MySQL on a tiny VM** for the assignment; specify **when** aggregates (e.g. monthly-by-region) and **when** a **warehouse** win.  
5. **Risk** — Call out **PII** in **`customerDim`**, **backup/DR**, **IAM**, and **cost** as you would in a real proposal.

**Constraint (from your brief):** Phase 1 assumes the **smallest practical VM** and **MySQL**; your design must still show a **credible path** to object storage + **ETL** + eventual **warehouse**.

**Success criteria (for your write-up):** agreed **revenue/profit** definitions, **refresh SLA** (e.g. daily batch), **PII** handling, **90-day pilot** scope, and **post-go-live** checks (freshness, failed-job alerts, who owns on-call).

### Do the fields “match” Wayfair (or any big e-comm)?

**Conceptually, yes**—this is the **shape** most retail / e-commerce analytics teams use:

| Your CSV concept | Typical e-commerce / Wayfair-style meaning |
|------------------|---------------------------------------------|
| `factSales` (line grain, `SALES`, `QUANTITY`, `DISCOUNT`, `PROFIT`) | **Order line** economics—what finance and merchandising care about |
| `orderDim` (`ORDER_DATE`, `SHIP_DATE`, ship mode) | **Order lifecycle** and **fulfillment** KPIs (critical when delivery is heavy) |
| `productDim` + category / subcategory | **Catalog hierarchy** (SKU → class → department) |
| `customerDim` + `segmentDim` | **Who** bought and **segment** (consumer, B2B, etc.) |
| `geographyDim` + city / state / region / country | **Where** demand and margin show up |

**Literally, no**—the files are a **small, generic teaching star schema** (same family as common “superstore” samples: sample order IDs, limited rows). Real Wayfair would have **many more** entities (suppliers, carriers, returns, web events, inventory positions, etc.) and different naming. For your **solutions-engineering story**, you are allowed to say: *“We use this schema as a **proxy** for order-line revenue analytics at a Wayfair-class retailer.”*

---

## What *you* do as the Solutions Engineer (pre-sales + post-sales)

Titles vary (**Solutions Engineer**, **Solutions Architect**, **Cloud Architect**). For **this project**, you cover both sides of the deal:

**Pre-sales (before they commit)**  
1. **Discovery** — What breaks today (trust, speed, cost, skills)? What does “good” look like in 6–12 months?  
2. **Business → architecture** — Map “trusted revenue by geo and ship mode” to **landing**, **ETL**, **MySQL pilot**, **IAM**, **network**, **backup**, **monitoring**.  
3. **Design & evidence** — Diagrams, written proposal, **risks/mitigations**, optional **workshop / PoC** using this **star schema** (`factSales` + dims, time via **`orderDim`**).  
4. **Work with sales** — They own the relationship; you own **technical credibility** and **feasibility**.  
5. **Honest differentiation** — Why *your* cloud fits **batch analytics**, **MySQL constraint**, and a **path to a warehouse**—without hand-waving.

**Post-sales (after they sign—or in your story, “implementation phase”)**  
6. **Validate the build** — Does what they built match **data lineage** from sources → staging → **`factSales`** / dims?  
7. **Cutover & hygiene** — Checklists for **migration weekend**, **rollback**, **smoke tests** (e.g. monthly revenue vs legacy).  
8. **Operate** — **Runbooks**, on-call **escalation path**, **alerting** on ETL failures and **SLA** misses.  
9. **Adoption** — Office hours, **office of the CIO**-style Q&A, **BI** connection patterns.  
10. **Expand** — When to add **aggregate facts**, **partitioning**, or move heavy queries to a **warehouse**.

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
- **Exit ramp:** land files in **object storage**, ETL to **columnar warehouse** when latency or concurrency hurts

**Rough sizing (order of magnitude, not a quote):** ~23k fact rows + low thousands of dim rows → **fits comfortably** in a **1–2 vCPU, 2–4 GB RAM** MySQL for lab/pilot if queries are bounded (aggregates + indexes).

---

## [B] — AWS vs Google: how to pick (and a default for your story)

Use the same criteria a buyer uses: **team skills, data stack, BI tool, partner ecosystem, pricing model, region/compliance**.

| Criterion | AWS (angle) | Google Cloud (angle) |
|-----------|-------------|----------------------|
| **Warehouse / analytics SQL** | Redshift, Athena + S3; Glue ETL | BigQuery (serverless SQL at scale) |
| **Operational MySQL (pilot)** | Amazon RDS MySQL | Cloud SQL for MySQL |
| **Object landing zone** | S3 | Cloud Storage |
| **ETL / orchestration** | Glue, MWAA (Airflow), Step Functions | Dataflow, Cloud Composer, Workflows |
| **BI** | QuickSight; or Tableau/Looker elsewhere | Looker / Looker Studio + BigQuery |
| **Narrative for *your* assignment** | Strong if you want “data lake + RDS pilot → Redshift later” | Strong if you want “GCS + Cloud SQL pilot → BigQuery marts” |

**Suggestion for your independent study:** Pick **one** cloud and write the **whole** architecture consistently. **Google** is slightly easier to tell a clean “MySQL pilot → BigQuery” story; **AWS** is slightly easier if you want maximum service breadth and “S3 as system of record.” Either is defensible if you document tradeoffs.

---

## Cursor as “client” + A/B testing (practical)

**You** = Solutions Engineer. **Cursor** = the customer.

**Client mode — system prompt idea (paste in chat):**  
“You are the **Director of Data Platform** (not the solutions engineer) at a large home-goods e-commerce company, Wayfair-scale. I am the **Solutions Engineer** from [AWS/Google/Azure] presenting a design. Push back on my architecture. Ask for proof: backup, security, cost, and what happens **after** go-live. Only accept a **phased plan** with a **90-day pilot** and clear **post-sales** handoff.”

**A/B two designs:**  
- **A:** MySQL-only pilot on a single VM; batch ETL from CSV/S3 analog.  
- **B:** Same pilot + **one** aggregate mart + **object storage** landing.  

Ask the agent which fails first under load and **why**.

---

## Link library (open or attach in your write-up)

**Star schema / modeling**

- [Kimball dimensional modeling](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/) (conceptual reference; book hub)  
- [Star schema vs snowflake (Microsoft Learn)](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)  

**MySQL on cloud (pilot DB)**

- [Amazon RDS for MySQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_MySQL.html)  
- [Cloud SQL for MySQL (Google)](https://cloud.google.com/sql/docs/mysql)  

**ETL / data integration (overview)**

- [AWS Glue](https://docs.aws.amazon.com/glue/)  
- [Google Cloud Dataflow](https://cloud.google.com/dataflow/docs)  

**Warehouses (when you outgrow tiny MySQL)**

- [Amazon Redshift](https://docs.aws.amazon.com/redshift/)  
- [BigQuery documentation](https://cloud.google.com/bigquery/docs)  
- [Athena + S3](https://docs.aws.amazon.com/athena/)  

**Security / well-architected**

- [AWS Well-Architected — Security pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)  
- [Google Cloud security foundations](https://cloud.google.com/architecture/security-foundations)  

**Cost**

- [AWS Pricing Calculator](https://calculator.aws/)  
- [Google Cloud Pricing Calculator](https://cloud.google.com/products/calculator)  

---

## Data cleaning & fact table

**Source CSVs** in this folder are treated as **raw** extracts. The cleaning script validates foreign keys, normalizes dates on `orderDim`, strips whitespace, drops duplicate `SALES_KEY` rows if any, and writes **clean** copies.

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

Load order: dimensions first (respecting FK order in `01_schema_mysql.sql`), then `fact_sales`, then create the view. Use `LOAD DATA LOCAL INFILE` or any ETL tool pointing at `data/clean/`.

---

## Files in this folder

| File / path | Purpose |
|-------------|--------|
| `Questions` | Original assignment notes |
| `*.csv` | Raw dimension + fact extracts |
| `0. erd.png` | ERD diagram (if present) |
| `scripts/clean_and_build_fact.py` | Clean data + build **`fact_sales.csv`** |
| `data/clean/` | Cleaned CSVs (regenerate with script) |
| `sql/` | MySQL DDL + enriched view |
| `GITHUB_SETUP.md` | Create repo & `git push` steps |
| `README.md` | This guide |

---

## Next steps (for you)

1. Push this folder to its **own** GitHub repo — follow **`GITHUB_SETUP.md`**.  
2. Run **`python3 scripts/clean_and_build_fact.py`** after updating raw CSVs.  
3. Load **`data/clean/`** into **RDS** or **Cloud SQL** using **`sql/01_schema_mysql.sql`**, then **`02_enriched_fact_view.sql`**.  
4. Paste **scenario + [A] / [B]** into your design doc or extend this README.

If you tell me **AWS or Google** as your final choice, a follow-up doc can be a **single end-to-end reference diagram** in text (VPC / network, ETL, MySQL, future warehouse) aligned to this dataset only.
