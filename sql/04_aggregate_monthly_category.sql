-- Aggregate fact: monthly revenue, profit and volume by category × sub_category.
-- Powers the BA guardrail KPI ("% negative-profit lines") and the top-5 concentration
-- secondary KPI. See ../workshops/02_BA_WORKSHOP_FINDINGS.md §3.4.

DROP TABLE IF EXISTS fact_sales_monthly_category;

CREATE TABLE fact_sales_monthly_category AS
SELECT
  DATE_FORMAT(o.order_date, '%Y-%m')                       AS month_key,
  cat.category_id,
  MAX(cat.category)                                         AS category,
  sc.subcategory_id,
  MAX(sc.sub_category)                                      AS sub_category,
  COUNT(*)                                                  AS line_count,
  SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END)             AS neg_profit_line_count,
  SUM(f.sales)                                              AS total_sales,
  SUM(f.profit)                                             AS total_profit,
  SUM(f.quantity)                                           AS total_quantity
FROM fact_sales f
JOIN order_dim       o  ON o.order_key       = f.order_key
JOIN product_dim     p  ON p.product_id      = f.product_key
JOIN subcategory_dim sc ON sc.subcategory_id = p.subcategory_id
JOIN category_dim    cat ON cat.category_id  = sc.category_id
WHERE o.order_date IS NOT NULL
GROUP BY month_key, cat.category_id, sc.subcategory_id;

ALTER TABLE fact_sales_monthly_category
  ADD PRIMARY KEY (month_key, category_id, subcategory_id);
