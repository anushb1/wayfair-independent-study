-- E3 — Unprofitable-customer flag.
-- Target: beat the "stay-the-same" baseline on forward-negative recall by >=10pp.
-- Baseline finding from DS: 19.04% of customers are net-negative lifetime.
-- See ../../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md §3 E3.

-- 1. Build a per-customer snapshot at the model-evaluation cut-off (2017-06-30).
--    Features are "everything known before the cut-off";
--    label is "net profit in the 6 months AFTER the cut-off".
CREATE OR REPLACE TABLE `retailer_curated.train_customer_loss` AS
WITH cut_date AS (SELECT DATE '2017-06-30' AS d),
past AS (
  SELECT
    f.customer_key,
    MAX(o.order_date)                                    AS last_order,
    COUNT(DISTINCT f.order_key)                          AS orders_past,
    SUM(f.sales)                                         AS sales_past,
    SUM(f.profit)                                        AS profit_past,
    AVG(f.discount)                                      AS avg_discount,
    SUM(IF(f.discount >= 0.30, 1, 0)) / COUNT(*)         AS share_lines_disc_30,
    MAX(seg.segment)                                     AS segment,
    APPROX_TOP_COUNT(r.region, 1)[OFFSET(0)].value       AS dominant_region,
    APPROX_TOP_COUNT(sc.sub_category, 1)[OFFSET(0)].value AS dominant_sub_category
  FROM `retailer_curated.fact_sales` f
  JOIN `retailer_curated.order_dim`       o   ON o.order_key       = f.order_key
  JOIN `retailer_curated.product_dim`     p   ON p.product_id      = f.product_key
  JOIN `retailer_curated.subcategory_dim` sc  ON sc.subcategory_id = p.subcategory_id
  JOIN `retailer_curated.geography_dim`   g   ON g.geography_id    = f.geography_key
  JOIN `retailer_curated.region_dim`      r   ON r.region_id       = g.region_id
  JOIN `retailer_curated.customer_dim`    c   ON c.customer_id     = f.customer_key
  JOIN `retailer_curated.segment_dim`     seg ON seg.segment_id    = c.segment_id
  CROSS JOIN cut_date
  WHERE o.order_date <= cut_date.d
  GROUP BY f.customer_key
),
future AS (
  SELECT
    f.customer_key,
    SUM(f.profit) AS profit_future_6m
  FROM `retailer_curated.fact_sales` f
  JOIN `retailer_curated.order_dim` o ON o.order_key = f.order_key
  CROSS JOIN cut_date
  WHERE o.order_date >  cut_date.d
    AND o.order_date <= DATE_ADD(cut_date.d, INTERVAL 6 MONTH)
  GROUP BY f.customer_key
)
SELECT
  past.customer_key,
  DATE_DIFF(cut_date.d, past.last_order, DAY)        AS recency_days,
  past.orders_past,
  past.sales_past,
  past.profit_past,
  past.avg_discount,
  past.share_lines_disc_30,
  past.segment,
  past.dominant_region,
  past.dominant_sub_category,
  IF(COALESCE(future.profit_future_6m, 0) < 0, 1, 0) AS y_future_loss
FROM past
LEFT JOIN future USING (customer_key)
CROSS JOIN cut_date;

-- 2. Train a logistic regression — interpretable coefficients matter here
--    because marketing wants to know which features drive the flag.
CREATE OR REPLACE MODEL `retailer_curated.m_customer_loss_flag`
OPTIONS (
  model_type         = 'LOGISTIC_REG',
  input_label_cols   = ['y_future_loss'],
  auto_class_weights = TRUE,
  max_iterations     = 20
) AS
SELECT
  * EXCEPT (customer_key)
FROM `retailer_curated.train_customer_loss`;

-- 3. Evaluate.
CREATE OR REPLACE TABLE `retailer_curated.m_customer_loss_eval` AS
SELECT *
FROM ML.EVALUATE(
  MODEL `retailer_curated.m_customer_loss_flag`,
  (SELECT * EXCEPT (customer_key) FROM `retailer_curated.train_customer_loss`)
);

-- 4. Monthly batch scoring feed for the CRM / marketing flag.
--    ML.PREDICT passes through all input columns, so customer_key is retained.
CREATE OR REPLACE TABLE `retailer_curated.customer_loss_flag` AS
SELECT
  customer_key,
  predicted_y_future_loss AS yhat,
  (SELECT prob
   FROM UNNEST(predicted_y_future_loss_probs) pr
   WHERE pr.label = 1) AS prob_future_loss
FROM ML.PREDICT(
  MODEL `retailer_curated.m_customer_loss_flag`,
  (SELECT * FROM `retailer_curated.train_customer_loss`)
);
