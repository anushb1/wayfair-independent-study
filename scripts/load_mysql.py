#!/usr/bin/env python3
"""
Load data/clean/*.csv into MySQL after sql/01_schema_mysql.sql has been applied.

Usage:
  pip install -r requirements.txt
  docker compose up -d
  python3 scripts/load_mysql.py

Env (optional):
  MYSQL_HOST=127.0.0.1 MYSQL_PORT=3307 MYSQL_USER=root MYSQL_PASSWORD=retailpass MYSQL_DB=retail_dw
"""

from __future__ import annotations

import csv
import os
import subprocess
import sys
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"


def conn_kwargs():
    return {
        "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.environ.get("MYSQL_PORT", "3307")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", "retailpass"),
        "database": os.environ.get("MYSQL_DB", "retail_dw"),
        "charset": "utf8mb4",
    }


def read_rows(name: str) -> tuple[list[str], list[dict]]:
    path = CLEAN / name
    with path.open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def parse_date(s: str):
    s = (s or "").strip()
    return s if s else None


def main() -> int:
    if not CLEAN.is_dir():
        print("Missing", CLEAN, file=sys.stderr)
        return 1

    try:
        c = pymysql.connect(**conn_kwargs())
    except pymysql.err.OperationalError as e:
        print(
            "Cannot connect to MySQL. Start the DB first:\n"
            "  docker compose up -d\n"
            "Wait until healthy, then retry.\n",
            file=sys.stderr,
        )
        print(e, file=sys.stderr)
        return 1

    with c.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for tbl in (
            "fact_sales",
            "order_dim",
            "geography_dim",
            "product_dim",
            "subcategory_dim",
            "category_dim",
            "customer_dim",
            "segment_dim",
            "city_dim",
            "state_dim",
            "region_dim",
            "country_dim",
            "shipmode_dim",
        ):
            cur.execute(f"DROP TABLE IF EXISTS {tbl}")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")
    c.commit()
    c.close()

    schema_path = ROOT / "sql" / "01_schema_mysql.sql"
    # Apply DDL via mysql client in the container (handles multi-statement file reliably).
    try:
        subprocess.run(
            [
                "docker",
                "compose",
                "-f",
                str(ROOT / "docker-compose.yml"),
                "exec",
                "-T",
                "db",
                "mysql",
                "-uroot",
                "-pretailpass",
                "retail_dw",
            ],
            stdin=schema_path.open("rb"),
            cwd=str(ROOT),
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(
            "Could not apply schema via `docker compose exec`. "
            "Apply sql/01_schema_mysql.sql manually, then re-run this script.\n",
            file=sys.stderr,
        )
        print(e, file=sys.stderr)
        return 1

    c = pymysql.connect(**conn_kwargs())

    def executemany(sql: str, rows: list[tuple]):
        if not rows:
            return 0
        with c.cursor() as cur:
            cur.executemany(sql, rows)
        c.commit()
        return len(rows)

    # 1 country
    _, rows = read_rows("countryDim.csv")
    n = executemany(
        "INSERT INTO country_dim (country_id, country) VALUES (%s, %s)",
        [(int(r["COUNTRY_ID"]), r["COUNTRY"]) for r in rows],
    )
    print(f"country_dim: {n}")

    _, rows = read_rows("regionDim.csv")
    n = executemany(
        "INSERT INTO region_dim (region_id, region, country_id) VALUES (%s, %s, %s)",
        [(int(r["REGION_ID"]), r["REGION"], int(r["COUNTRY_ID"])) for r in rows],
    )
    print(f"region_dim: {n}")

    _, rows = read_rows("stateDim.csv")
    n = executemany(
        "INSERT INTO state_dim (state_id, state, region_id) VALUES (%s, %s, %s)",
        [(int(r["STATE_ID"]), r["STATE"], int(r["REGION_ID"])) for r in rows],
    )
    print(f"state_dim: {n}")

    _, rows = read_rows("cityDim.csv")
    n = executemany(
        "INSERT INTO city_dim (city_id, city, state_id) VALUES (%s, %s, %s)",
        [(int(r["CITY_ID"]), r["CITY"], int(r["STATE_ID"])) for r in rows],
    )
    print(f"city_dim: {n}")

    _, rows = read_rows("segmentDim.csv")
    n = executemany(
        "INSERT INTO segment_dim (segment_id, segment) VALUES (%s, %s)",
        [(int(r["SEGMENT_ID"]), r["SEGMENT"]) for r in rows],
    )
    print(f"segment_dim: {n}")

    _, rows = read_rows("categoryDim.csv")
    n = executemany(
        "INSERT INTO category_dim (category_id, category) VALUES (%s, %s)",
        [(int(r["CATEGORY_ID"]), r["CATEGORY"]) for r in rows],
    )
    print(f"category_dim: {n}")

    _, rows = read_rows("subCategoryDim.csv")
    n = executemany(
        "INSERT INTO subcategory_dim (subcategory_id, sub_category, category_id) VALUES (%s, %s, %s)",
        [(int(r["SUBCATEGORY_ID"]), r["SUB_CATEGORY"], int(r["CATEGORY_ID"])) for r in rows],
    )
    print(f"subcategory_dim: {n}")

    _, rows = read_rows("productDim.csv")
    n = executemany(
        "INSERT INTO product_dim (product_id, source_product_id, product_name, subcategory_id) VALUES (%s, %s, %s, %s)",
        [
            (
                int(r["PRODUCT_ID"]),
                r.get("SOURCE_PRODUCT_ID") or None,
                r.get("PRODUCT_NAME") or None,
                int(r["SUBCATEGORY_ID"]),
            )
            for r in rows
        ],
    )
    print(f"product_dim: {n}")

    _, rows = read_rows("geographyDim.csv")
    n = executemany(
        "INSERT INTO geography_dim (geography_id, country_id, region_id, state_id, city_id, postal_code) VALUES (%s,%s,%s,%s,%s,%s)",
        [
            (
                int(r["GEOGRAPHY_ID"]),
                int(r["COUNTRY_ID"]),
                int(r["REGION_ID"]),
                int(r["STATE_ID"]),
                int(r["CITY_ID"]),
                r.get("POSTAL_CODE") or "",
            )
            for r in rows
        ],
    )
    print(f"geography_dim: {n}")

    _, rows = read_rows("shipModeDim.csv")
    n = executemany(
        "INSERT INTO shipmode_dim (shipmode_id, ship_mode) VALUES (%s, %s)",
        [(int(r["SHIPMODE_ID"]), r["SHIP_MODE"]) for r in rows],
    )
    print(f"shipmode_dim: {n}")

    _, rows = read_rows("customerDim.csv")
    n = executemany(
        "INSERT INTO customer_dim (customer_id, source_customer_id, customer_name, segment_id) VALUES (%s,%s,%s,%s)",
        [
            (
                int(r["CUSTOMER_ID"]),
                r.get("SOURCE_CUSTOMER_ID") or None,
                r.get("CUSTOMER_NAME") or None,
                int(r["SEGMENT_ID"]),
            )
            for r in rows
        ],
    )
    print(f"customer_dim: {n}")

    _, rows = read_rows("orderDim.csv")
    o_rows = []
    for r in rows:
        od = parse_date(r.get("ORDER_DATE", ""))
        sd = parse_date(r.get("SHIP_DATE", ""))
        o_rows.append(
            (
                int(r["ORDER_KEY"]),
                r.get("SOURCE_ORDER_ID") or None,
                od,
                sd,
                int(r["SHIPMODE_ID"]),
            )
        )
    n = executemany(
        "INSERT INTO order_dim (order_key, source_order_id, order_date, ship_date, shipmode_id) VALUES (%s,%s,%s,%s,%s)",
        o_rows,
    )
    print(f"order_dim: {n}")

    _, rows = read_rows("fact_sales.csv")
    f_rows = []
    for r in rows:
        f_rows.append(
            (
                int(r["SALES_KEY"]),
                int(r["ORDER_KEY"]),
                int(r["CUSTOMER_KEY"]),
                int(r["PRODUCT_KEY"]),
                int(r["GEOGRAPHY_KEY"]),
                float(r["SALES"]),
                float(r["QUANTITY"]),
                float(r["DISCOUNT"]),
                float(r["PROFIT"]),
            )
        )
    n = executemany(
        "INSERT INTO fact_sales (sales_key, order_key, customer_key, product_key, geography_key, sales, quantity, discount, profit) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        f_rows,
    )
    print(f"fact_sales: {n}")

    c.close()

    view_path = ROOT / "sql" / "02_enriched_fact_view.sql"
    try:
        subprocess.run(
            [
                "docker",
                "compose",
                "-f",
                str(ROOT / "docker-compose.yml"),
                "exec",
                "-T",
                "db",
                "mysql",
                "-uroot",
                "-pretailpass",
                "retail_dw",
            ],
            stdin=view_path.open("rb"),
            cwd=str(ROOT),
            check=True,
        )
        print("Created v_fact_sales_enriched.")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Note: create the view manually: mysql ... < sql/02_enriched_fact_view.sql", file=sys.stderr)

    agg_path = ROOT / "sql" / "03_aggregate_monthly_region.sql"
    if agg_path.exists():
        try:
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "-f",
                    str(ROOT / "docker-compose.yml"),
                    "exec",
                    "-T",
                    "db",
                    "mysql",
                    "-uroot",
                    "-pretailpass",
                    "retail_dw",
                ],
                stdin=agg_path.open("rb"),
                cwd=str(ROOT),
                check=True,
            )
            print("Built aggregate table (if defined in 03_aggregate_monthly_region.sql).")
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    print("Load complete. Next: docker compose exec -T db mysql ... < sql/examples/01_monthly_revenue.sql")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
