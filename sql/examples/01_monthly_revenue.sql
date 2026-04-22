-- Revenue and profit by calendar month (order date)

SELECT
  DATE_FORMAT(o.order_date, '%Y-%m') AS month,
  ROUND(SUM(f.sales), 2) AS revenue,
  ROUND(SUM(f.profit), 2) AS profit,
  SUM(f.quantity) AS units
FROM fact_sales f
JOIN order_dim o ON o.order_key = f.order_key
WHERE o.order_date IS NOT NULL
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY month;
