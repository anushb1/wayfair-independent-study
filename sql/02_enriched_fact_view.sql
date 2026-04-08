-- Analytic view: line-level fact + common dimensions (run after tables are loaded).

CREATE OR REPLACE VIEW v_fact_sales_enriched AS
SELECT
  f.sales_key,
  f.order_key,
  o.order_date,
  o.ship_date,
  sm.ship_mode,
  f.customer_key,
  c.customer_name,
  seg.segment,
  f.product_key,
  p.product_name,
  sc.sub_category,
  cat.category,
  f.geography_key,
  g.postal_code,
  ci.city,
  st.state,
  r.region,
  co.country,
  f.sales,
  f.quantity,
  f.discount,
  f.profit
FROM fact_sales f
JOIN order_dim o ON o.order_key = f.order_key
LEFT JOIN shipmode_dim sm ON sm.shipmode_id = o.shipmode_id
JOIN customer_dim c ON c.customer_id = f.customer_key
LEFT JOIN segment_dim seg ON seg.segment_id = c.segment_id
JOIN product_dim p ON p.product_id = f.product_key
LEFT JOIN subcategory_dim sc ON sc.subcategory_id = p.subcategory_id
LEFT JOIN category_dim cat ON cat.category_id = sc.category_id
JOIN geography_dim g ON g.geography_id = f.geography_key
LEFT JOIN city_dim ci ON ci.city_id = g.city_id
LEFT JOIN state_dim st ON st.state_id = g.state_id
LEFT JOIN region_dim r ON r.region_id = g.region_id
LEFT JOIN country_dim co ON co.country_id = g.country_id;
