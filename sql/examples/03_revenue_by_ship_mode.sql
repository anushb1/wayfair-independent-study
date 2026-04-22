-- Revenue by ship mode (order header)

SELECT
  sm.ship_mode,
  ROUND(SUM(f.sales), 2) AS revenue,
  COUNT(DISTINCT f.order_key) AS order_count,
  COUNT(*) AS line_count
FROM fact_sales f
JOIN order_dim o ON o.order_key = f.order_key
JOIN shipmode_dim sm ON sm.shipmode_id = o.shipmode_id
GROUP BY sm.shipmode_id, sm.ship_mode
ORDER BY revenue DESC;
