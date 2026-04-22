-- E2 — Line-level negative-profit classifier.
-- Target: beat the "discount >= 0.30" single-rule baseline by >=5pp AUC-PR.
-- Baseline numbers are computed in ../07_discount_cliff_rule.sql.
-- See ../../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md §3 E2.

-- 1. Build the training set from the curated enriched view.
--    Features are the drivers surfaced in the DS workshop (§2.3, §2.1).
CREATE OR REPLACE TABLE `retailer_curated.train_line_loss` AS
SELECT
  f.sales_key,
  f.discount,
  IF(f.discount >= 0.20, 1, 0)                      AS f_disc_20,
  IF(f.discount >= 0.30, 1, 0)                      AS f_disc_30,
  f.quantity,
  CASE
    WHEN f.quantity <= 2 THEN 'low'
    WHEN f.quantity <= 5 THEN 'mid'
    ELSE 'high'
  END                                                AS f_qty_bucket,
  sc.sub_category                                    AS f_sub_category,
  cat.category                                       AS f_category,
  r.region                                           AS f_region,
  seg.segment                                        AS f_segment,
  EXTRACT(MONTH FROM o.order_date)                   AS f_month,
  EXTRACT(YEAR  FROM o.order_date)                   AS f_year,
  IF(f.profit < 0, 1, 0)                             AS y_neg_profit
FROM `retailer_curated.fact_sales` f
JOIN `retailer_curated.order_dim`      o  ON o.order_key       = f.order_key
JOIN `retailer_curated.product_dim`    p  ON p.product_id      = f.product_key
JOIN `retailer_curated.subcategory_dim` sc ON sc.subcategory_id = p.subcategory_id
JOIN `retailer_curated.category_dim`   cat ON cat.category_id  = sc.category_id
JOIN `retailer_curated.geography_dim`  g  ON g.geography_id    = f.geography_key
JOIN `retailer_curated.region_dim`     r  ON r.region_id       = g.region_id
JOIN `retailer_curated.customer_dim`   c  ON c.customer_id     = f.customer_key
JOIN `retailer_curated.segment_dim`    seg ON seg.segment_id   = c.segment_id;

-- 2. Train a boosted-tree classifier. Holdout is last 6 months.
CREATE OR REPLACE MODEL `retailer_curated.m_line_loss_classifier`
OPTIONS (
  model_type         = 'BOOSTED_TREE_CLASSIFIER',
  input_label_cols   = ['y_neg_profit'],
  auto_class_weights = TRUE,
  max_iterations     = 50,
  enable_global_explain = TRUE
) AS
SELECT
  * EXCEPT (sales_key)
FROM `retailer_curated.train_line_loss`
WHERE f_year < 2017 OR (f_year = 2017 AND f_month <= 6);

-- 3. Evaluate on the holdout.
CREATE OR REPLACE TABLE `retailer_curated.m_line_loss_eval` AS
SELECT *
FROM ML.EVALUATE(
  MODEL `retailer_curated.m_line_loss_classifier`,
  (SELECT * EXCEPT (sales_key)
   FROM `retailer_curated.train_line_loss`
   WHERE f_year = 2017 AND f_month > 6)
);

-- 4. Nightly batch scoring for Looker.
CREATE OR REPLACE TABLE `retailer_curated.line_loss_risk` AS
SELECT
  t.sales_key,
  p.predicted_y_neg_profit                        AS yhat,
  (SELECT prob
   FROM UNNEST(p.predicted_y_neg_profit_probs) pr
   WHERE pr.label = 1)                            AS prob_neg_profit
FROM ML.PREDICT(
  MODEL `retailer_curated.m_line_loss_classifier`,
  (SELECT * FROM `retailer_curated.train_line_loss`)
) p
JOIN `retailer_curated.train_line_loss` t USING (sales_key);

-- 5. Global feature importance (for the pitch tile).
CREATE OR REPLACE TABLE `retailer_curated.m_line_loss_feature_importance` AS
SELECT *
FROM ML.GLOBAL_EXPLAIN(MODEL `retailer_curated.m_line_loss_classifier`);
