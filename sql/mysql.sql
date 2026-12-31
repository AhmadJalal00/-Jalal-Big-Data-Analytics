-- Import the generated stores.csv via the MySQL Workbench Table Data Import Wizard.
-- Keep the store and county codes as text. Connect Power BI to the resulting table.
CREATE DATABASE IF NOT EXISTS bda_iowa;
USE bda_iowa;
CREATE TABLE IF NOT EXISTS stores(
 store_no VARCHAR(30) PRIMARY KEY, store_city VARCHAR(100) NOT NULL,
 county_name VARCHAR(100), county_fips_code VARCHAR(5)
);
SELECT COUNT(*) AS rows_loaded, COUNT(DISTINCT store_no) AS unique_stores FROM stores;
