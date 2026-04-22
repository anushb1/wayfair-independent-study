-- Optional aggregate fact: monthly revenue & profit by region (fewer rows → faster dashboards on small MySQL).

DROP TABLE IF EXISTS fact_sales_monthly_region;

CREATE TABLE fact_sales_monthly_region AS
SELECT
  DATE_FORMAT(o.order_date, '%Y-%m') AS month_key,
  r.region_id,
  MAX(r.region) AS region,
  COUNT(*) AS line_count,
  SUM(f.sales) AS total_sales,
  SUM(f.profit) AS total_profit
FROM fact_sales f
JOIN order_dim o ON o.order_key = f.order_key
JOIN geography_dim g ON g.geography_id = f.geography_key
JOIN region_dim r ON r.region_id = g.region_id
WHERE o.order_date IS NOT NULL
GROUP BY month_key, r.region_id;

ALTER TABLE fact_sales_monthly_region
  ADD PRIMARY KEY (month_key, region_id);
