-- E2 baseline rule: "discount ≥ 0.30 ⇒ predict negative-profit".
-- This is the single-rule baseline the BQML boosted-tree classifier must beat.
-- Lives here as the MySQL fallback so the pilot still has *something* even before
-- the BigQuery layer is wired. See ../workshops/05_DS_WORKSHOP_FINDINGS.md §2.1 and
-- ../workshops/06_ML_HYPOTHESES_AND_EXPERIMENTS.md §3 E2.

-- 7a. Per-line labels + the baseline prediction.
CREATE OR REPLACE VIEW v_discount_cliff_labels AS
SELECT
  f.sales_key,
  f.order_key,
  f.product_key,
  f.discount,
  f.sales,
  f.profit,
  CASE WHEN f.profit < 0 THEN 1 ELSE 0 END                 AS y_neg_profit,
  CASE WHEN f.discount >= 0.30 THEN 1 ELSE 0 END           AS yhat_rule_0_30,
  CASE WHEN f.discount >= 0.20 THEN 1 ELSE 0 END           AS yhat_rule_0_20
FROM fact_sales f;

-- 7b. Baseline confusion matrix — numbers we quote in the Looker "guardrail"
-- tile and the numbers E2 must beat. Expected (whole snapshot):
--   rule >= 0.30:  precision ~96.3%, recall ~70.7%, neg-rate-captured 70.7%
--   rule >= 0.20:  precision ~94.0%, recall ~83.4%
SELECT
  'rule_>=0.30'                                            AS rule,
  SUM(CASE WHEN yhat_rule_0_30 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END) AS tp,
  SUM(CASE WHEN yhat_rule_0_30 = 1 AND y_neg_profit = 0 THEN 1 ELSE 0 END) AS fp,
  SUM(CASE WHEN yhat_rule_0_30 = 0 AND y_neg_profit = 1 THEN 1 ELSE 0 END) AS fn,
  SUM(CASE WHEN yhat_rule_0_30 = 0 AND y_neg_profit = 0 THEN 1 ELSE 0 END) AS tn,
  ROUND(100.0 *
    SUM(CASE WHEN yhat_rule_0_30 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END) /
    NULLIF(SUM(CASE WHEN yhat_rule_0_30 = 1 THEN 1 ELSE 0 END), 0), 2)   AS precision_pct,
  ROUND(100.0 *
    SUM(CASE WHEN yhat_rule_0_30 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END) /
    NULLIF(SUM(CASE WHEN y_neg_profit = 1 THEN 1 ELSE 0 END), 0), 2)     AS recall_pct
FROM v_discount_cliff_labels
UNION ALL
SELECT
  'rule_>=0.20',
  SUM(CASE WHEN yhat_rule_0_20 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END),
  SUM(CASE WHEN yhat_rule_0_20 = 1 AND y_neg_profit = 0 THEN 1 ELSE 0 END),
  SUM(CASE WHEN yhat_rule_0_20 = 0 AND y_neg_profit = 1 THEN 1 ELSE 0 END),
  SUM(CASE WHEN yhat_rule_0_20 = 0 AND y_neg_profit = 0 THEN 1 ELSE 0 END),
  ROUND(100.0 *
    SUM(CASE WHEN yhat_rule_0_20 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END) /
    NULLIF(SUM(CASE WHEN yhat_rule_0_20 = 1 THEN 1 ELSE 0 END), 0), 2),
  ROUND(100.0 *
    SUM(CASE WHEN yhat_rule_0_20 = 1 AND y_neg_profit = 1 THEN 1 ELSE 0 END) /
    NULLIF(SUM(CASE WHEN y_neg_profit = 1 THEN 1 ELSE 0 END), 0), 2)
FROM v_discount_cliff_labels;
