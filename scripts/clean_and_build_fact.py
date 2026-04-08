#!/usr/bin/env python3
"""
Clean dimension + fact CSVs, validate FKs, write data/clean/ and a build report.
Uses only the Python standard library.

FK naming in source data:
  factSales.ORDER_KEY     -> orderDim.ORDER_KEY
  factSales.CUSTOMER_KEY  -> customerDim.CUSTOMER_ID
  factSales.PRODUCT_KEY   -> productDim.PRODUCT_ID
  factSales.GEOGRAPHY_KEY -> geographyDim.GEOGRAPHY_ID
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT
CLEAN = ROOT / "data" / "clean"
REPORT = ROOT / "data" / "reports"


def read_csv_dicts(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return (r.fieldnames or [], rows)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def strip_all_strings(rows: list[dict]) -> None:
    for row in rows:
        for k, v in list(row.items()):
            if isinstance(v, str):
                row[k] = v.strip()


def parse_iso_date(s: str) -> str | None:
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def normalize_order_dim(rows: list[dict]) -> tuple[list[dict], int]:
    bad = 0
    out = []
    for row in rows:
        od = parse_iso_date(row.get("ORDER_DATE", ""))
        sd = parse_iso_date(row.get("SHIP_DATE", ""))
        if not od:
            bad += 1
        new = dict(row)
        new["ORDER_DATE"] = od or ""
        new["SHIP_DATE"] = sd or ""
        out.append(new)
    return out, bad


def to_float(s: str) -> float:
    try:
        return float(s)
    except (TypeError, ValueError):
        return float("nan")


def clean_fact_rows(
    fact_rows: list[dict],
    order_keys: set,
    customer_ids: set,
    product_ids: set,
    geo_ids: set,
) -> tuple[list[dict], dict]:
    stats = defaultdict(int)
    clean_rows = []
    seen_sales_keys: set[int] = set()
    for row in fact_rows:
        try:
            sk = int(row["SALES_KEY"])
        except (KeyError, ValueError):
            stats["bad_sales_key"] += 1
            continue
        if sk in seen_sales_keys:
            stats["dup_sales_key"] += 1
            continue
        seen_sales_keys.add(sk)

        try:
            ok = int(row["ORDER_KEY"])
            ck = int(row["CUSTOMER_KEY"])
            pk = int(row["PRODUCT_KEY"])
            gk = int(row["GEOGRAPHY_KEY"])
        except (KeyError, ValueError):
            stats["bad_fk_parse"] += 1
            continue

        if ok not in order_keys:
            stats["orphan_order"] += 1
            continue
        if ck not in customer_ids:
            stats["orphan_customer"] += 1
            continue
        if pk not in product_ids:
            stats["orphan_product"] += 1
            continue
        if gk not in geo_ids:
            stats["orphan_geography"] += 1
            continue

        sales = to_float(row.get("SALES", "0"))
        qty = to_float(row.get("QUANTITY", "0"))
        disc = to_float(row.get("DISCOUNT", "0"))
        profit = to_float(row.get("PROFIT", "0"))
        if any(math.isnan(x) for x in (sales, qty, disc, profit)):
            stats["bad_measure"] += 1
            continue

        clean_rows.append(
            {
                "SALES_KEY": sk,
                "ORDER_KEY": ok,
                "CUSTOMER_KEY": ck,
                "PRODUCT_KEY": pk,
                "GEOGRAPHY_KEY": gk,
                "SALES": f"{sales:.2f}",
                "QUANTITY": f"{qty:.0f}" if qty == int(qty) else f"{qty}",
                "DISCOUNT": f"{disc:.2f}",
                "PROFIT": f"{profit:.2f}",
            }
        )
    stats["kept"] = len(clean_rows)
    stats["input"] = len(fact_rows)
    return clean_rows, dict(stats)


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)

    report: dict = {"steps": []}

    files_dims = [
        "categoryDim.csv",
        "subCategoryDim.csv",
        "productDim.csv",
        "customerDim.csv",
        "segmentDim.csv",
        "geographyDim.csv",
        "cityDim.csv",
        "stateDim.csv",
        "countryDim.csv",
        "regionDim.csv",
        "orderDim.csv",
        "shipModeDim.csv",
    ]

    order_keys = set()
    customer_ids = set()
    product_ids = set()
    geo_ids = set()

    for name in files_dims:
        path = RAW / name
        if not path.exists():
            report["steps"].append({"file": name, "skip": "missing"})
            continue
        cols, rows = read_csv_dicts(path)
        strip_all_strings(rows)
        extra: dict = {}
        if name == "orderDim.csv":
            rows, bad_dates = normalize_order_dim(rows)
            extra["bad_order_dates"] = bad_dates
        write_csv(CLEAN / name, cols, rows)
        if name == "orderDim.csv":
            order_keys = {int(r["ORDER_KEY"]) for r in rows if str(r.get("ORDER_KEY", "")).isdigit()}
        if name == "customerDim.csv":
            customer_ids = {int(r["CUSTOMER_ID"]) for r in rows if str(r.get("CUSTOMER_ID", "")).isdigit()}
        if name == "productDim.csv":
            product_ids = {int(r["PRODUCT_ID"]) for r in rows if str(r.get("PRODUCT_ID", "")).isdigit()}
        if name == "geographyDim.csv":
            geo_ids = {int(r["GEOGRAPHY_ID"]) for r in rows if str(r.get("GEOGRAPHY_ID", "")).isdigit()}
        report["steps"].append({"file": name, "rows_out": len(rows), **extra})

    fact_path = RAW / "factSales.csv"
    _, fact_rows = read_csv_dicts(fact_path)
    strip_all_strings(fact_rows)
    clean_facts, fstats = clean_fact_rows(
        fact_rows, order_keys, customer_ids, product_ids, geo_ids
    )
    fact_cols = [
        "SALES_KEY",
        "ORDER_KEY",
        "CUSTOMER_KEY",
        "PRODUCT_KEY",
        "GEOGRAPHY_KEY",
        "SALES",
        "QUANTITY",
        "DISCOUNT",
        "PROFIT",
    ]
    write_csv(CLEAN / "fact_sales.csv", fact_cols, clean_facts)
    report["fact_clean_stats"] = fstats

    report_path = REPORT / "clean_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps({"ok": True, "clean_dir": str(CLEAN), "fact_stats": fstats}, indent=2))


if __name__ == "__main__":
    main()
