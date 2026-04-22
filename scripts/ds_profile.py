"""Data-science flavored profile of the star schema for the Week-2 DS workshop.

Goes beyond the BA profile (which asks "is the data clean and what does it say?")
and asks the DS-shaped questions:
    - What's the shape of the time series? (trend, seasonality, YoY growth)
    - Where is discount hurting profit? (discount-band effect, elasticity proxy)
    - How correlated are the measures?
    - What's the basket / engagement shape? (sub-categories per order)
    - What does the customer distribution look like? (Pareto, RFM-ish)
    - Which product-tail patterns matter? (revenue concentration)
    - What features separate negative-profit lines from positive ones?

Writes a single JSON blob to workshops/ds_profile_output.json.

Run:
    .venv/bin/python scripts/ds_profile.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent  # independent-study/
ROOT = REPO  # CSVs live at the repo root (committed alongside data/clean/)
OUT = REPO / "workshops" / "ds_profile_output.json"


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


def enrich(d):
    order = d["order"].copy()
    order["ORDER_DATE"] = pd.to_datetime(order["ORDER_DATE"])
    order["SHIP_DATE"] = pd.to_datetime(order["SHIP_DATE"])
    order["LEAD_DAYS"] = (order["SHIP_DATE"] - order["ORDER_DATE"]).dt.days

    f = d["fact"].merge(
        order[["ORDER_KEY", "ORDER_DATE", "SHIP_DATE", "SHIPMODE_ID", "LEAD_DAYS"]],
        on="ORDER_KEY", how="left",
    )
    f["YEAR"] = f["ORDER_DATE"].dt.year
    f["MONTH"] = f["ORDER_DATE"].dt.month
    f["YM"] = f["ORDER_DATE"].dt.to_period("M")
    f["DOW"] = f["ORDER_DATE"].dt.dayofweek  # 0=Mon

    prod = d["product"].merge(
        d["subcategory"][["SUBCATEGORY_ID", "SUB_CATEGORY", "CATEGORY_ID"]],
        on="SUBCATEGORY_ID", how="left",
    ).merge(d["category"], on="CATEGORY_ID", how="left")
    f = f.merge(prod[["PRODUCT_ID", "SUB_CATEGORY", "CATEGORY"]],
                left_on="PRODUCT_KEY", right_on="PRODUCT_ID", how="left")

    geo = d["geography"].merge(d["region"][["REGION_ID", "REGION"]], on="REGION_ID", how="left")
    f = f.merge(geo[["GEOGRAPHY_ID", "REGION"]],
                left_on="GEOGRAPHY_KEY", right_on="GEOGRAPHY_ID", how="left")

    seg = d["segment"].set_index("SEGMENT_ID")["SEGMENT"].to_dict()
    cust = d["customer"].copy()
    cust["SEGMENT"] = cust["SEGMENT_ID"].map(seg)
    f = f.merge(cust[["CUSTOMER_ID", "SEGMENT"]],
                left_on="CUSTOMER_KEY", right_on="CUSTOMER_ID", how="left")

    shipmode = d["shipmode"].set_index("SHIPMODE_ID")["SHIP_MODE"].to_dict()
    f["SHIP_MODE"] = f["SHIPMODE_ID"].map(shipmode)
    return f, order


def round_float(x, n=4):
    if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))):
        return None
    return round(float(x), n)


def profile(d):
    f, order = enrich(d)
    out = {}

    # ----------- 1. Time series shape -----------
    monthly = f.groupby("YM").agg(
        sales=("SALES", "sum"),
        profit=("PROFIT", "sum"),
        lines=("SALES_KEY", "count"),
        orders=("ORDER_KEY", "nunique"),
    )
    monthly.index = monthly.index.astype(str)
    out["monthly_series"] = {
        "months_observed": int(len(monthly)),
        "sales_min_month": (monthly["sales"].idxmin(), round_float(monthly["sales"].min(), 2)),
        "sales_max_month": (monthly["sales"].idxmax(), round_float(monthly["sales"].max(), 2)),
        "sales_by_month_sample": monthly["sales"].round(2).to_dict(),
    }

    # YoY growth of total sales
    yearly = f.groupby("YEAR").agg(sales=("SALES", "sum"), profit=("PROFIT", "sum"))
    yearly["sales_yoy_pct"] = yearly["sales"].pct_change() * 100
    yearly["profit_yoy_pct"] = yearly["profit"].pct_change() * 100
    out["yearly"] = {
        str(y): {k: round_float(v, 2) for k, v in row.to_dict().items()}
        for y, row in yearly.iterrows()
    }

    # Month-of-year seasonality (average across years, % of annual mean)
    moy = f.groupby("MONTH")["SALES"].sum()
    moy_index = (moy / moy.mean() * 100).round(1)
    out["month_of_year_seasonality_index"] = moy_index.to_dict()
    out["seasonality_peak_month"] = int(moy_index.idxmax())
    out["seasonality_trough_month"] = int(moy_index.idxmin())
    out["seasonality_peak_vs_trough_ratio"] = round_float(moy.max() / moy.min(), 2)

    # Day-of-week pattern
    dow_map = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
    dow = f.groupby("DOW")["SALES"].sum()
    out["day_of_week_sales"] = {dow_map[k]: round_float(v, 2) for k, v in dow.items()}

    # ----------- 2. Discount effect / elasticity proxy -----------
    bands = pd.cut(
        f["DISCOUNT"],
        bins=[-0.01, 0.0001, 0.1, 0.2, 0.3, 0.5, 0.7, 1.01],
        labels=["0", "0-10", "10-20", "20-30", "30-50", "50-70", "70+"],
        include_lowest=True,
    )
    by_band = f.groupby(bands, observed=True).agg(
        lines=("SALES_KEY", "count"),
        sales=("SALES", "sum"),
        profit=("PROFIT", "sum"),
        avg_qty=("QUANTITY", "mean"),
        pct_neg_profit=("PROFIT", lambda s: (s < 0).mean() * 100),
        margin_pct=("SALES", lambda s: None),
    )
    by_band["margin_pct"] = (
        f.groupby(bands, observed=True).apply(
            lambda g: g["PROFIT"].sum() / g["SALES"].sum() * 100 if g["SALES"].sum() else 0,
            include_groups=False,
        )
    ).round(2)
    by_band["pct_neg_profit"] = by_band["pct_neg_profit"].round(2)
    by_band["avg_qty"] = by_band["avg_qty"].round(2)
    by_band["sales"] = by_band["sales"].round(2)
    by_band["profit"] = by_band["profit"].round(2)
    out["discount_band_effect"] = by_band.reset_index().to_dict(orient="records")

    # simple linear slope of profit on discount
    x = f["DISCOUNT"].values
    y = f["PROFIT"].values
    slope, intercept = np.polyfit(x, y, 1)
    out["profit_on_discount_ols_slope_per_10pct"] = round_float(slope * 0.1, 2)
    out["profit_on_discount_intercept"] = round_float(intercept, 2)

    # correlations
    corr = f[["SALES", "QUANTITY", "DISCOUNT", "PROFIT", "LEAD_DAYS"]].corr().round(3)
    out["correlation_matrix"] = corr.to_dict()

    # ----------- 3. Basket / engagement proxy -----------
    subcat_per_order = f.groupby("ORDER_KEY")["SUB_CATEGORY"].nunique()
    cat_per_order = f.groupby("ORDER_KEY")["CATEGORY"].nunique()
    lines_per_order = f.groupby("ORDER_KEY")["SALES_KEY"].count()
    out["basket"] = {
        "subcats_per_order_mean": round_float(subcat_per_order.mean(), 2),
        "subcats_per_order_median": int(subcat_per_order.median()),
        "subcats_per_order_max": int(subcat_per_order.max()),
        "orders_with_1_subcat_pct": round_float((subcat_per_order == 1).mean() * 100, 2),
        "orders_with_3plus_subcats_pct": round_float((subcat_per_order >= 3).mean() * 100, 2),
        "cats_per_order_mean": round_float(cat_per_order.mean(), 2),
        "orders_touching_all_3_categories_pct": round_float((cat_per_order == 3).mean() * 100, 2),
        "lines_per_order_mean": round_float(lines_per_order.mean(), 2),
        "lines_per_order_max": int(lines_per_order.max()),
    }

    # ----------- 4. Customer distribution / Pareto -----------
    cust_sales = f.groupby("CUSTOMER_KEY")["SALES"].sum().sort_values(ascending=False)
    cust_profit = f.groupby("CUSTOMER_KEY")["PROFIT"].sum().sort_values(ascending=False)
    cum_sales = cust_sales.cumsum() / cust_sales.sum()
    cum_profit = cust_profit.cumsum() / cust_profit.sum()
    n_cust = len(cust_sales)
    top_decile = int(np.ceil(n_cust * 0.1))
    top_quintile = int(np.ceil(n_cust * 0.2))
    out["customer_pareto"] = {
        "n_customers": n_cust,
        "top_10pct_share_of_sales": round_float(cum_sales.iloc[top_decile - 1] * 100, 2),
        "top_20pct_share_of_sales": round_float(cum_sales.iloc[top_quintile - 1] * 100, 2),
        "top_10pct_share_of_profit": round_float(cum_profit.iloc[top_decile - 1] * 100, 2),
        "customers_with_negative_lifetime_profit": int((cust_profit < 0).sum()),
        "customers_with_negative_lifetime_profit_pct": round_float((cust_profit < 0).mean() * 100, 2),
    }

    # RFM-ish summary
    snapshot = f["ORDER_DATE"].max()
    rfm = f.groupby("CUSTOMER_KEY").agg(
        recency_days=("ORDER_DATE", lambda s: (snapshot - s.max()).days),
        frequency_orders=("ORDER_KEY", "nunique"),
        monetary_sales=("SALES", "sum"),
        monetary_profit=("PROFIT", "sum"),
    )
    out["rfm_summary"] = {
        "recency_days_p25_p50_p75": [int(rfm["recency_days"].quantile(q)) for q in (0.25, 0.5, 0.75)],
        "frequency_orders_p25_p50_p75": [int(rfm["frequency_orders"].quantile(q)) for q in (0.25, 0.5, 0.75)],
        "monetary_sales_p25_p50_p75": [round_float(rfm["monetary_sales"].quantile(q), 2) for q in (0.25, 0.5, 0.75)],
    }

    # ----------- 5. Product tail / Pareto -----------
    prod_sales = f.groupby("PRODUCT_KEY")["SALES"].sum().sort_values(ascending=False)
    cum = prod_sales.cumsum() / prod_sales.sum()
    n_prod = len(prod_sales)
    n_products_for_80pct_sales = int((cum <= 0.8).sum()) + 1
    out["product_pareto"] = {
        "n_products": n_prod,
        "n_products_for_80pct_sales": n_products_for_80pct_sales,
        "pct_products_for_80pct_sales": round_float(n_products_for_80pct_sales / n_prod * 100, 1),
        "top_10_products_share_of_sales": round_float(prod_sales.head(10).sum() / prod_sales.sum() * 100, 2),
    }

    # ----------- 6. Negative-profit conditional rates -----------
    neg = f["PROFIT"] < 0
    def rate_by(col):
        r = f.groupby(col).apply(lambda g: (g["PROFIT"] < 0).mean() * 100, include_groups=False).round(2)
        return r.sort_values(ascending=False).head(10).to_dict()
    out["neg_profit_rate_by_subcategory_top"] = rate_by("SUB_CATEGORY")
    out["neg_profit_rate_by_region"] = rate_by("REGION")
    out["neg_profit_rate_by_shipmode"] = rate_by("SHIP_MODE")
    out["neg_profit_rate_by_segment"] = rate_by("SEGMENT")

    # By discount band (already partially above)
    neg_by_band = f.groupby(bands, observed=True).apply(
        lambda g: (g["PROFIT"] < 0).mean() * 100, include_groups=False
    ).round(2)
    out["neg_profit_rate_by_discount_band"] = neg_by_band.to_dict()

    # Joint: discount ≥30% AND Furniture sub-categories
    heavy_disc = f["DISCOUNT"] >= 0.3
    out["share_of_neg_profit_explained_by_discount_ge_30pct"] = round_float(
        f.loc[neg & heavy_disc].shape[0] / neg.sum() * 100, 2
    )
    out["neg_profit_rate_when_discount_ge_30pct"] = round_float(
        (f.loc[heavy_disc, "PROFIT"] < 0).mean() * 100, 2
    )
    out["neg_profit_rate_when_discount_lt_20pct"] = round_float(
        (f.loc[f["DISCOUNT"] < 0.2, "PROFIT"] < 0).mean() * 100, 2
    )

    # ----------- 7. Ship-lead anomalies -----------
    negative_lead = (order["LEAD_DAYS"] < 0).sum()
    long_standard = order.merge(d["shipmode"], on="SHIPMODE_ID")
    long_standard_flag = (long_standard["SHIP_MODE"] == "Standard Class") & (long_standard["LEAD_DAYS"] > 7)
    out["ship_lead_anomalies"] = {
        "negative_lead_days_count": int(negative_lead),
        "standard_class_over_7_days_count": int(long_standard_flag.sum()),
        "same_day_with_lead_gt_0_count": int(
            ((long_standard["SHIP_MODE"] == "Same Day") & (long_standard["LEAD_DAYS"] > 0)).sum()
        ),
    }

    # ----------- 8. Outliers -----------
    q_hi = f["SALES"].quantile(0.99)
    q_lo = f["SALES"].quantile(0.01)
    out["sales_line_outliers"] = {
        "p01": round_float(q_lo, 2),
        "p99": round_float(q_hi, 2),
        "share_of_sales_from_top_1pct_lines": round_float(
            f.loc[f["SALES"] >= q_hi, "SALES"].sum() / f["SALES"].sum() * 100, 2
        ),
        "top_1pct_line_count": int((f["SALES"] >= q_hi).sum()),
    }

    return out


def main():
    d = load()
    r = profile(d)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, indent=2, default=str))
    print(json.dumps(r, indent=2, default=str))


if __name__ == "__main__":
    main()
