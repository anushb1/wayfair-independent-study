-- E1 — Monthly revenue forecast by region.
-- Target: beat seasonal-naive MAPE by ≥20% on a 6-month holdout.
-- Runs inside BigQuery (BQML). Dataset assumed: `retailer_curated`.
-- See ../../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md §3 E1.

-- 1. Build the training input from the curated monthly-region aggregate.
--    We work at month-start granularity; ARIMA_PLUS auto-detects yearly seasonality.
CREATE OR REPLACE TABLE `retailer_curated.train_monthly_region` AS
SELECT
  PARSE_DATE('%Y-%m', month_key) AS order_month,
  region,
  SUM(total_sales)               AS sales
FROM `retailer_curated.fact_sales_monthly_region`
GROUP BY order_month, region;

-- 2. Train one ARIMA_PLUS per region via TIME_SERIES_ID.
CREATE OR REPLACE MODEL `retailer_curated.m_forecast_monthly_region`
OPTIONS (
  model_type = 'ARIMA_PLUS',
  time_series_timestamp_col = 'order_month',
  time_series_data_col      = 'sales',
  time_series_id_col        = 'region',
  holiday_region            = 'US',
  auto_arima                = TRUE,
  data_frequency            = 'MONTHLY'
) AS
SELECT order_month, region, sales
FROM `retailer_curated.train_monthly_region`
WHERE order_month < DATE '2017-07-01';   -- hold out last 6 months

-- 3. Evaluate against the 6-month holdout.
CREATE OR REPLACE TABLE `retailer_curated.m_forecast_eval` AS
SELECT *
FROM ML.EVALUATE(
  MODEL `retailer_curated.m_forecast_monthly_region`,
  (SELECT order_month, region, sales
   FROM `retailer_curated.train_monthly_region`
   WHERE order_month >= DATE '2017-07-01')
);

-- 4. Produce the forward forecast (next 3 months) for the Looker tile.
CREATE OR REPLACE TABLE `retailer_curated.forecast_monthly_region` AS
SELECT *
FROM ML.FORECAST(
  MODEL `retailer_curated.m_forecast_monthly_region`,
  STRUCT(3 AS horizon, 0.9 AS confidence_level)
);

-- 5. Seasonal-naive baseline on the same holdout (the number BQML must beat).
CREATE OR REPLACE TABLE `retailer_curated.baseline_seasonal_naive_eval` AS
WITH labels AS (
  SELECT order_month, region, sales
  FROM `retailer_curated.train_monthly_region`
  WHERE order_month >= DATE '2017-07-01'
),
predictions AS (
  SELECT
    DATE_ADD(order_month, INTERVAL 12 MONTH) AS order_month,
    region,
    sales                                     AS predicted_sales
  FROM `retailer_curated.train_monthly_region`
  WHERE order_month BETWEEN DATE '2016-07-01' AND DATE '2016-12-31'
)
SELECT
  l.region,
  AVG(ABS(l.sales - p.predicted_sales) / NULLIF(l.sales, 0)) AS mape
FROM labels l
JOIN predictions p
  USING (order_month, region)
GROUP BY l.region;
