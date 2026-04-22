-- Revenue by region (via geography → region)

SELECT
  r.region,
  ROUND(SUM(f.sales), 2) AS revenue,
  ROUND(SUM(f.profit), 2) AS profit,
  COUNT(*) AS line_count
FROM fact_sales f
JOIN geography_dim g ON g.geography_id = f.geography_key
JOIN region_dim r ON r.region_id = g.region_id
GROUP BY r.region_id, r.region
ORDER BY revenue DESC;
