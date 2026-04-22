-- Guardrail KPI: % negative-profit order lines, sliced by the dimensions
-- that surfaced as drivers in the DS workshop (discount band, sub_category, region).
-- Baseline (full snapshot): 17.95% of lines are negative-profit.
-- See ../workshops/03_PROBLEM_AND_KPIS.md §3.2 and ../workshops/05_DS_WORKSHOP_FINDINGS.md §2.3.

-- 6a. Weekly guardrail series — drives the Looker alert.
CREATE OR REPLACE VIEW v_guardrail_weekly AS
SELECT
  YEAR(o.order_date)                                     AS yr,
  WEEK(o.order_date, 3)                                  AS iso_week,  -- mode 3 = ISO
  COUNT(*)                                               AS lines_total,
  SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END)          AS lines_neg,
  ROUND(100.0 * SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 2)
                                                         AS pct_neg_profit,
  SUM(f.sales)                                           AS total_sales,
  SUM(f.profit)                                          AS total_profit
FROM fact_sales f
JOIN order_dim o ON o.order_key = f.order_key
WHERE o.order_date IS NOT NULL
GROUP BY YEAR(o.order_date), WEEK(o.order_date, 3);

-- 6b. Weekly guardrail by sub_category — surfaces Tables / Bookcases / Supplies.
CREATE OR REPLACE VIEW v_guardrail_weekly_by_subcategory AS
SELECT
  YEAR(o.order_date)                              AS yr,
  WEEK(o.order_date, 3)                           AS iso_week,
  sc.sub_category,
  COUNT(*)                                        AS lines_total,
  SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END)   AS lines_neg,
  ROUND(100.0 * SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 2)
                                                  AS pct_neg_profit,
  SUM(f.profit)                                   AS total_profit
FROM fact_sales f
JOIN order_dim       o  ON o.order_key       = f.order_key
JOIN product_dim     p  ON p.product_id      = f.product_key
JOIN subcategory_dim sc ON sc.subcategory_id = p.subcategory_id
WHERE o.order_date IS NOT NULL
GROUP BY YEAR(o.order_date), WEEK(o.order_date, 3), sc.sub_category;

-- 6c. Weekly guardrail by region — surfaces Central.
CREATE OR REPLACE VIEW v_guardrail_weekly_by_region AS
SELECT
  YEAR(o.order_date)                              AS yr,
  WEEK(o.order_date, 3)                           AS iso_week,
  r.region,
  COUNT(*)                                        AS lines_total,
  SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END)   AS lines_neg,
  ROUND(100.0 * SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 2)
                                                  AS pct_neg_profit
FROM fact_sales f
JOIN order_dim    o ON o.order_key    = f.order_key
JOIN geography_dim g ON g.geography_id = f.geography_key
JOIN region_dim   r ON r.region_id    = g.region_id
WHERE o.order_date IS NOT NULL
GROUP BY YEAR(o.order_date), WEEK(o.order_date, 3), r.region;
