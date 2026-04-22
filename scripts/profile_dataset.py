"""Profile the fictional retailer star schema for the Week-2 BA workshop.

Produces every number referenced in
  workshops/02_BA_WORKSHOP_FINDINGS.md
  workshops/03_PROBLEM_AND_KPIS.md

Run from the independent-study/ folder:
    .venv/bin/python scripts/profile_dataset.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent  # independent-study/
ROOT = REPO  # CSVs live at the repo root (committed alongside data/clean/)
OUT = REPO / "workshops" / "profile_output.json"


def load():
    read = lambda name: pd.read_csv(ROOT / name)
    return {
        "fact": read("factSales.csv"),
        "order": read("orderDim.csv"),
        "customer": read("customerDim.csv"),
        "product": read("productDim.csv"),
        "geography": read("geographyDim.csv"),
        "category": read("categoryDim.csv"),
        "subcategory": read("subCategoryDim.csv"),
        "segment": read("segmentDim.csv"),
        "shipmode": read("shipModeDim.csv"),
        "region": read("regionDim.csv"),
        "state": read("stateDim.csv"),
        "city": read("cityDim.csv"),
        "country": read("countryDim.csv"),
    }


def pct(n, d):
    return round(100.0 * n / d, 2) if d else 0.0


def profile(d):
    fact = d["fact"]
    order = d["order"].copy()
    order["ORDER_DATE"] = pd.to_datetime(order["ORDER_DATE"])
    order["SHIP_DATE"] = pd.to_datetime(order["SHIP_DATE"])

    r = {}

    # -------------------------- 1.1 factSales --------------------------
    r["fact_rows"] = int(len(fact))
    r["fact_distinct_orders"] = int(fact["ORDER_KEY"].nunique())
    r["fact_distinct_customers"] = int(fact["CUSTOMER_KEY"].nunique())
    r["fact_distinct_products"] = int(fact["PRODUCT_KEY"].nunique())
    r["sales_min"] = float(fact["SALES"].min())
    r["sales_median"] = float(fact["SALES"].median())
    r["sales_max"] = float(fact["SALES"].max())
    r["sales_sum"] = float(fact["SALES"].sum())
    r["sales_nonpositive"] = int((fact["SALES"] <= 0).sum())

    disc_bins = pd.cut(
        fact["DISCOUNT"],
        bins=[-0.01, 0.0001, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01],
        labels=["0", "0–0.1", "0.1–0.2", "0.2–0.3", "0.3–0.4", "0.4–0.5",
                "0.5–0.6", "0.6–0.7", "0.7–0.8", "0.8–0.9", "0.9–1.0"],
        include_lowest=True,
    )
    r["discount_histogram"] = {str(k): int(v) for k, v in disc_bins.value_counts().sort_index().items()}
    r["discount_max"] = float(fact["DISCOUNT"].max())

    neg_profit = fact[fact["PROFIT"] < 0]
    r["profit_neg_pct"] = pct(len(neg_profit), len(fact))
    r["profit_sum"] = float(fact["PROFIT"].sum())
    r["profit_min"] = float(fact["PROFIT"].min())
    r["profit_max"] = float(fact["PROFIT"].max())

    # Formula check: SALES ≈ (SALES / ((1 - DISCOUNT) * QUANTITY)) * QUANTITY * (1 - DISCOUNT)
    # Better check: implied unit_price is consistent within a PRODUCT_KEY (same discount)
    fact_f = fact.copy()
    fact_f = fact_f[(fact_f["QUANTITY"] > 0) & (fact_f["DISCOUNT"] < 1)]
    fact_f["implied_unit_price"] = fact_f["SALES"] / (fact_f["QUANTITY"] * (1 - fact_f["DISCOUNT"]))
    unit_price_std_by_product = fact_f.groupby("PRODUCT_KEY")["implied_unit_price"].std(ddof=0)
    # products where implied unit price varies by >5% of its mean
    unit_price_mean = fact_f.groupby("PRODUCT_KEY")["implied_unit_price"].mean()
    cv = (unit_price_std_by_product / unit_price_mean).fillna(0)
    r["products_with_unstable_unit_price_pct"] = pct(int((cv > 0.05).sum()), int(len(cv)))

    # -------------------------- 1.2 orderDim --------------------------
    r["order_date_min"] = str(order["ORDER_DATE"].min().date())
    r["order_date_max"] = str(order["ORDER_DATE"].max().date())
    orders_per_month = order.groupby(order["ORDER_DATE"].dt.to_period("M"))["ORDER_KEY"].nunique()
    r["orders_per_month_min"] = int(orders_per_month.min())
    r["orders_per_month_mean"] = round(float(orders_per_month.mean()), 1)
    r["orders_per_month_max"] = int(orders_per_month.max())

    order["LEAD_DAYS"] = (order["SHIP_DATE"] - order["ORDER_DATE"]).dt.days
    shipmode = d["shipmode"].set_index("SHIPMODE_ID")["SHIP_MODE"].to_dict()
    lead_by_mode = order.groupby("SHIPMODE_ID")["LEAD_DAYS"].median()
    r["ship_lead_median_by_mode"] = {shipmode[k]: float(v) for k, v in lead_by_mode.items()}

    mode_mix = order["SHIPMODE_ID"].map(shipmode).value_counts(normalize=True) * 100
    r["ship_mode_mix_pct"] = {k: round(float(v), 1) for k, v in mode_mix.items()}

    # -------------------------- 1.3 customer / segment ------------------
    seg = d["segment"].set_index("SEGMENT_ID")["SEGMENT"].to_dict()
    cust_seg = d["customer"].copy()
    cust_seg["SEGMENT"] = cust_seg["SEGMENT_ID"].map(seg)
    r["customers_per_segment"] = cust_seg["SEGMENT"].value_counts().to_dict()

    orders_per_customer = fact.groupby("CUSTOMER_KEY")["ORDER_KEY"].nunique()
    total_cust = len(orders_per_customer)
    r["customers_1_order_pct"] = pct(int((orders_per_customer == 1).sum()), total_cust)
    r["customers_2_orders_pct"] = pct(int((orders_per_customer == 2).sum()), total_cust)
    r["customers_3plus_orders_pct"] = pct(int((orders_per_customer >= 3).sum()), total_cust)
    r["orders_per_customer_median"] = float(orders_per_customer.median())
    r["orders_per_customer_max"] = int(orders_per_customer.max())

    r["customer_pii_columns"] = [c for c in d["customer"].columns if c.upper() in ("CUSTOMER_NAME",)]

    # -------------------------- 1.4 product hierarchy -------------------
    prod = d["product"].copy()
    sub = d["subcategory"].set_index("SUBCATEGORY_ID")
    cat = d["category"].set_index("CATEGORY_ID")["CATEGORY"].to_dict()
    prod["SUB_CATEGORY"] = prod["SUBCATEGORY_ID"].map(sub["SUB_CATEGORY"])
    prod["CATEGORY"] = prod["SUBCATEGORY_ID"].map(sub["CATEGORY_ID"]).map(cat)

    products_per_sub = prod.groupby("SUB_CATEGORY").size()
    r["products_per_sub_min"] = int(products_per_sub.min())
    r["products_per_sub_max"] = int(products_per_sub.max())
    subs_per_cat = prod.groupby("CATEGORY")["SUB_CATEGORY"].nunique()
    r["subcats_per_cat"] = subs_per_cat.to_dict()

    # join fact to product hierarchy
    fact_p = fact.merge(prod[["PRODUCT_ID", "SUB_CATEGORY", "CATEGORY"]],
                        left_on="PRODUCT_KEY", right_on="PRODUCT_ID", how="left")
    top_sales = fact_p.groupby("SUB_CATEGORY")["SALES"].sum().sort_values(ascending=False).head(5)
    r["top5_subcat_by_sales"] = {k: round(float(v), 2) for k, v in top_sales.items()}
    top_profit = fact_p.groupby("SUB_CATEGORY")["PROFIT"].sum().sort_values(ascending=False).head(5)
    r["top5_subcat_by_profit"] = {k: round(float(v), 2) for k, v in top_profit.items()}
    neg_profit_subs = fact_p.groupby("SUB_CATEGORY")["PROFIT"].sum()
    r["negative_profit_subcategories"] = {k: round(float(v), 2) for k, v in neg_profit_subs[neg_profit_subs < 0].sort_values().items()}

    # -------------------------- 1.5 geography ---------------------------
    geo = d["geography"].merge(d["region"][["REGION_ID", "REGION"]], on="REGION_ID", how="left")
    geo = geo.merge(d["state"][["STATE_ID", "STATE"]], on="STATE_ID", how="left")
    geo = geo.merge(d["city"][["CITY_ID", "CITY"]], on="CITY_ID", how="left")

    fact_g = fact.merge(geo[["GEOGRAPHY_ID", "REGION", "STATE", "CITY"]],
                        left_on="GEOGRAPHY_KEY", right_on="GEOGRAPHY_ID", how="left")
    r["regions_present"] = sorted(fact_g["REGION"].dropna().unique().tolist())
    r["states_covered"] = int(fact_g["STATE"].nunique())
    r["cities_covered"] = int(fact_g["CITY"].nunique())

    region_sales = fact_g.groupby("REGION")["SALES"].sum().sort_values(ascending=False)
    r["sales_by_region"] = {k: round(float(v), 2) for k, v in region_sales.items()}
    r["top_region_sales_pct"] = round(100 * region_sales.iloc[0] / region_sales.sum(), 1)
    region_profit = fact_g.groupby("REGION")["PROFIT"].sum().sort_values(ascending=False)
    r["profit_by_region"] = {k: round(float(v), 2) for k, v in region_profit.items()}

    # -------------------------- 1.6 referential integrity ---------------
    r["orphan_order_key"] = int((~fact["ORDER_KEY"].isin(order["ORDER_KEY"])).sum())
    r["orphan_customer_key"] = int((~fact["CUSTOMER_KEY"].isin(d["customer"]["CUSTOMER_ID"])).sum())
    r["orphan_product_key"] = int((~fact["PRODUCT_KEY"].isin(d["product"]["PRODUCT_ID"])).sum())
    r["orphan_geography_key"] = int((~fact["GEOGRAPHY_KEY"].isin(d["geography"]["GEOGRAPHY_ID"])).sum())
    r["duplicate_sales_key"] = int(fact["SALES_KEY"].duplicated().sum())

    # -------------------------- guardrail support -----------------------
    r["profit_margin_overall_pct"] = round(100 * fact["PROFIT"].sum() / fact["SALES"].sum(), 2)
    # profit per order
    ppo = fact.groupby("ORDER_KEY")["PROFIT"].sum()
    r["profit_per_order_median"] = round(float(ppo.median()), 2)
    r["profit_per_order_neg_pct"] = pct(int((ppo < 0).sum()), len(ppo))

    return r


def main():
    d = load()
    r = profile(d)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, indent=2, default=str))
    print(json.dumps(r, indent=2, default=str))


if __name__ == "__main__":
    main()
