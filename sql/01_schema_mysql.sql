-- Star schema for Wayfair-style independent study (MySQL 8+).
-- Load CSVs from data/clean/ with LOAD DATA or your ETL tool.

SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS category_dim (
  category_id INT PRIMARY KEY,
  category VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS subcategory_dim (
  subcategory_id INT PRIMARY KEY,
  sub_category VARCHAR(255) NOT NULL,
  category_id INT,
  FOREIGN KEY (category_id) REFERENCES category_dim (category_id)
);

CREATE TABLE IF NOT EXISTS product_dim (
  product_id INT PRIMARY KEY,
  source_product_id VARCHAR(64),
  product_name VARCHAR(512),
  subcategory_id INT,
  FOREIGN KEY (subcategory_id) REFERENCES subcategory_dim (subcategory_id)
);

CREATE TABLE IF NOT EXISTS segment_dim (
  segment_id INT PRIMARY KEY,
  segment VARCHAR(128) NOT NULL
);

CREATE TABLE IF NOT EXISTS customer_dim (
  customer_id INT PRIMARY KEY,
  source_customer_id VARCHAR(64),
  customer_name VARCHAR(255),
  segment_id INT,
  FOREIGN KEY (segment_id) REFERENCES segment_dim (segment_id)
);

CREATE TABLE IF NOT EXISTS country_dim (
  country_id INT PRIMARY KEY,
  country VARCHAR(128) NOT NULL
);

CREATE TABLE IF NOT EXISTS region_dim (
  region_id INT PRIMARY KEY,
  region VARCHAR(128) NOT NULL,
  country_id INT NOT NULL,
  FOREIGN KEY (country_id) REFERENCES country_dim (country_id)
);

CREATE TABLE IF NOT EXISTS state_dim (
  state_id INT PRIMARY KEY,
  state VARCHAR(128) NOT NULL,
  region_id INT NOT NULL,
  FOREIGN KEY (region_id) REFERENCES region_dim (region_id)
);

CREATE TABLE IF NOT EXISTS city_dim (
  city_id INT PRIMARY KEY,
  city VARCHAR(128) NOT NULL,
  state_id INT NOT NULL,
  FOREIGN KEY (state_id) REFERENCES state_dim (state_id)
);

CREATE TABLE IF NOT EXISTS geography_dim (
  geography_id INT PRIMARY KEY,
  country_id INT,
  region_id INT,
  state_id INT,
  city_id INT,
  postal_code VARCHAR(32),
  FOREIGN KEY (country_id) REFERENCES country_dim (country_id),
  FOREIGN KEY (region_id) REFERENCES region_dim (region_id),
  FOREIGN KEY (state_id) REFERENCES state_dim (state_id),
  FOREIGN KEY (city_id) REFERENCES city_dim (city_id)
);

CREATE TABLE IF NOT EXISTS shipmode_dim (
  shipmode_id INT PRIMARY KEY,
  ship_mode VARCHAR(128) NOT NULL
);

CREATE TABLE IF NOT EXISTS order_dim (
  order_key INT PRIMARY KEY,
  source_order_id VARCHAR(64),
  order_date DATE,
  ship_date DATE,
  shipmode_id INT,
  FOREIGN KEY (shipmode_id) REFERENCES shipmode_dim (shipmode_id)
);

-- Fact: one row per order line (cleaned file: data/clean/fact_sales.csv)
CREATE TABLE IF NOT EXISTS fact_sales (
  sales_key INT PRIMARY KEY,
  order_key INT NOT NULL,
  customer_key INT NOT NULL,
  product_key INT NOT NULL,
  geography_key INT NOT NULL,
  sales DECIMAL(14, 4) NOT NULL,
  quantity DECIMAL(12, 4) NOT NULL,
  discount DECIMAL(14, 4) NOT NULL,
  profit DECIMAL(14, 4) NOT NULL,
  FOREIGN KEY (order_key) REFERENCES order_dim (order_key),
  FOREIGN KEY (customer_key) REFERENCES customer_dim (customer_id),
  FOREIGN KEY (product_key) REFERENCES product_dim (product_id),
  FOREIGN KEY (geography_key) REFERENCES geography_dim (geography_id),
  KEY idx_fact_order (order_key),
  KEY idx_fact_customer (customer_key),
  KEY idx_fact_product (product_key),
  KEY idx_fact_geo (geography_key)
);
