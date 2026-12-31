-- GoogleSQL. Set the default project to the one used by src/etl.py.
SELECT COUNT(*) AS lines, COUNT(DISTINCT line_id) AS distinct_lines,
       SUM(sales_bottles) AS bottles, ROUND(SUM(sales_dollars),2) AS usd
FROM sales_dw.transactions;

SELECT t.store_city, COUNT(*) AS lines, SUM(t.sales_bottles) AS units,
       COUNTIF(s.store_no IS NULL) AS missing_store, COUNTIF(i.item_no IS NULL) AS missing_item
FROM sales_dw.transactions AS t
LEFT JOIN sales_dw.stores AS s USING(store_no)
LEFT JOIN sales_dw.items AS i USING(item_no)
GROUP BY t.store_city ORDER BY units DESC;

-- Which months exceed the store's own previous monthly average quantity per line?
WITH monthly AS (
 SELECT store_no, DATE_TRUNC(ordered_on,MONTH) AS m, AVG(sales_bottles) AS mean_units
 FROM sales_dw.transactions GROUP BY store_no,m
), historic AS (
 SELECT *, AVG(mean_units) OVER (PARTITION BY store_no ORDER BY m
 ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_mean
 FROM monthly
)
SELECT *, SAFE_DIVIDE(mean_units-prior_mean,prior_mean) AS relative_change
FROM historic WHERE mean_units>prior_mean ORDER BY relative_change DESC;

SELECT 'client' AS method,COUNT(*) AS tags FROM survey.tags_client
UNION ALL SELECT 'pandas_gbq',COUNT(*) FROM survey.tags_gbq;
