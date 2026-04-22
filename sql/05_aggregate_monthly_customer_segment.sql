-- Aggregate fact: monthly revenue, profit and customer counts by segment.
-- Answers "is Consumer growing faster than Corporate?" for the Director of Analytics.
-- See ../workshops/02_BA_WORKSHOP_FINDINGS.md §3.4.

DROP TABLE IF EXISTS fact_sales_monthly_customer_segment;

CREATE TABLE fact_sales_monthly_customer_segment AS
SELECT
  DATE_FORMAT(o.order_date, '%Y-%m')                AS month_key,
  seg.segment_id,
  MAX(seg.segment)                                   AS segment,
  COUNT(*)                                           AS line_count,
  SUM(f.sales)                                       AS total_sales,
  SUM(f.profit)                                      AS total_profit,
  COUNT(DISTINCT f.customer_key)                     AS active_customers,
  COUNT(DISTINCT f.order_key)                        AS orders
FROM fact_sales f
JOIN order_dim    o   ON o.order_key    = f.order_key
JOIN customer_dim c   ON c.customer_id  = f.customer_key
JOIN segment_dim  seg ON seg.segment_id = c.segment_id
WHERE o.order_date IS NOT NULL
GROUP BY month_key, seg.segment_id;

ALTER TABLE fact_sales_monthly_customer_segment
  ADD PRIMARY KEY (month_key, segment_id);
