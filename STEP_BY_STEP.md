# Step-by-step: local warehouse + queries + portfolio wrap-up

This file is **only** the **ordered lab**: commands and checkpoints. It does **not** repeat the business scenario, data dictionary, or **[A]** answers—those live in **`EXPLORATION.md`**.

Do these in order. Paths assume you are in the **`independent-study`** folder (this repo root).

**Before you start**

| Read | Why |
|------|-----|
| **`ROLE_AND_SCOPE.md`** | External **Google Cloud** SE, customer = fictional retailer, **GCP-only** scope |
| **`EXPLORATION.md`** | Scenarios (migration + engagement KPIs), dimensions/fact notes, links, script/SQL reference |

---

## Step 1 — Prerequisites

- **Docker Desktop** installed and running ([docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/)).  
- **Python 3.10+** with `pip`.  
- **Git** (already set up if you cloned from GitHub).

---

## Step 2 — Python dependency

```bash
cd "/path/to/independent-study"
python3 -m pip install -r requirements.txt
```

---

## Step 3 — Start MySQL

```bash
docker compose up -d
```

Wait until the container is healthy (~30–60 seconds). Check:

```bash
docker compose ps
```

You should see `is-mysql` as healthy (or running without restart loops).

**Connection defaults (local pilot):**

| Setting | Value |
|---------|--------|
| Host | `127.0.0.1` |
| Port | `3307` |
| User | `root` |
| Password | `retailpass` |
| Database | `retail_dw` |

---

## Step 4 — Regenerate clean CSVs (if you changed raw data)

```bash
python3 scripts/clean_and_build_fact.py
```

Check `data/reports/clean_report.json` for row counts and issues.

---

## Step 5 — Load schema, data, view, aggregate table

```bash
python3 scripts/load_mysql.py
```

This script:

1. Drops existing study tables (if any).  
2. Applies `sql/01_schema_mysql.sql` via the MySQL client in Docker.  
3. Loads all rows from `data/clean/` into dimension and `fact_sales` tables.  
4. Applies `sql/02_enriched_fact_view.sql` (creates **`v_fact_sales_enriched`**).  
5. Applies `sql/03_aggregate_monthly_region.sql` (creates **`fact_sales_monthly_region`**).

If Docker is not running, fix Step 3 first.

---

## Step 6 — Run example analytics SQL

From the **`independent-study`** directory:

```bash
chmod +x scripts/run_sql.sh
./scripts/run_sql.sh sql/examples/01_monthly_revenue.sql
./scripts/run_sql.sh sql/examples/02_revenue_by_region.sql
./scripts/run_sql.sh sql/examples/03_revenue_by_ship_mode.sql
```

Or one-liner style:

```bash
docker compose exec -T db mysql -uroot -pretailpass retail_dw < sql/examples/01_monthly_revenue.sql
```

Read the `.sql` files—they are your **portfolio queries**.

---

## Step 7 — Google Cloud architecture write-up (assignment)

Open **`docs/CLOUD_ARCHITECTURE.md`** and complete it for **Google Cloud only** (Cloud Storage, Cloud SQL for MySQL for the pilot, ETL/orchestration, IAM, path to **BigQuery**). Do not split the main deliverable between clouds—see **`ROLE_AND_SCOPE.md`**.

Deliverables:

- One **diagram** (draw.io, Excalidraw, or PowerPoint).  
- **2–4 pages** covering ingest, ETL, MySQL pilot (Cloud SQL), security, cost, and “what’s next” for **BigQuery** / marts.

---

## Step 8 — Polish GitHub

- Confirm **`README.md`** still points to **`STEP_BY_STEP.md`** and **`EXPLORATION.md`** (overview vs lab vs exploration).  
- Commit and push:

```bash
git add .
git commit -m "Add step-by-step MySQL load, example queries, aggregate fact"
git push origin main
```

---

## Step 9 — Shut down (optional)

```bash
docker compose down
```

Data in the container is discarded unless you add a **volume** (not required for this lab).

---

## Troubleshooting

| Issue | What to try |
|--------|-------------|
| `Can't connect to MySQL` | `docker compose ps`, wait for health, confirm port **3307** free. |
| `docker: command not found` | Start Docker Desktop; on Mac, `docker` should be in PATH. |
| `repository not found` on `git push` | Run `gh auth setup-git` then push again. |
| Load errors on **product** rows | Re-run `clean_and_build_fact.py`; ensure `data/clean/` matches `sql/` column names. |

---

## What you’ve proven when done

- Cleaned **fact** + dimensions with FK discipline.  
- **Star schema** in MySQL with an **enriched view** and an **aggregate fact** for performance.  
- Repeatable **SQL analytics** and a path to document **Google Cloud** design.
