# Data dictionary

A row in analysis.csv or analysis.parquet is one sampled product line purchased by an Iowa Hy-Vee store. Amounts are nominal US dollars. Blank amounts mean unavailable. They must stay blank when a calculation requires an unavailable input. Codes are text, even if all their characters are digits.

## Sales extract and keys

The Iowa Department of Revenue supplies the first 16 fields through [Iowa Liquor Sales for Hy-Vee](https://data.iowa.gov/catalog/dataset/1080). Orders.csv preserves source labels. In the analysis table, labels are uppercase with repeated spaces collapsed and missing labels shown as UNKNOWN.

| Field | Type and units | Interpretation and valid values |
|---|---|---|
| invoice_id | Text | Original invoice reference. It may identify several lines. |
| ordered_on | Date | Store purchase date between 2021-01-01 and 2025-12-31 inclusive. |
| store_no | Text | Store identifier. Join to the latest sample store record. |
| store_city | Text | City at the time of sale. Four rows have no recorded city. |
| county_fips_code | Text | Five-digit US county identifier if available. Join to the map feature ID. |
| county_name | Text | County at sale or UNKNOWN. |
| category_name | Text | Product category recorded at sale. |
| vendor_name | Text | Supplier label recorded at sale. |
| item_no | Text | Item identifier for the many-to-one catalog join. |
| im_desc | Text | Description of the item at sale. |
| pack | Integer, bottles | Positive number of bottles in one case at sale. |
| bottle_volume_ml | Numeric, mL | Positive capacity per bottle. |
| state_bottle_cost | Decimal, USD/bottle | Historical acquisition cost to the state. Blank on 27,000 sample lines. |
| state_bottle_retail | Decimal, USD/bottle | Historical state selling price when supplied. |
| sales_bottles | Integer, bottles | Quantity above zero for retained lines. Regression target. Negative returns are counted separately in the population summaries. |
| sales_dollars | Decimal, USD | Published gross line amount. Use the recorded amount even when a price reconciliation flags the line. |
| month | Text, YYYY-MM | Calendar year and month of ordered_on. Sampling stratum. |
| line_id | Text | invoice_id plus a hyphen and a zero-padded within-invoice number. Unique within the frozen sample. Rebuilds from a revised source can change this number. |

## Catalog lookup

[The Iowa product catalog](https://data.iowa.gov/catalog/dataset/1029) contains 14,124 records. Products.csv and products.json consolidate these to 11,734 item numbers. All 30,000 sample lines matched. For price, cost and pack, retain a value only if there is exactly one distinct nonblank value for that item.

| Field | Type and units | Definition |
|---|---|---|
| catalog_variants | Integer | Number of catalog records for the item, at least one on a match. |
| cost_values | Integer | Count of distinct nonblank catalog unit costs. |
| catalog_cost | Decimal, USD/bottle | Agreed catalog unit cost, otherwise blank. |
| retail_values | Integer | Count of distinct nonblank retail prices. |
| catalog_price | Decimal, USD/bottle | Agreed catalog selling price, otherwise blank. |
| catalog_date | Date | Most recent catalog report date for that item. |
| catalog_pack | Numeric, bottles | Agreed catalog case size, otherwise blank. |
| pack_values | Integer | Count of distinct nonblank catalog pack sizes. |
| catalog_match | Binary | 1 if the left join found item_no, 0 otherwise. |

## Fields derived during preparation

| Field | Type and units | Definition |
|---|---|---|
| year | Integer | 2021 to 2025 from the order date. |
| weekday | Integer | Monday is 0 through Sunday is 6. |
| mo | Integer | January is 1 through December is 12. |
| unit_price | Decimal, USD/bottle | sales_dollars divided by sales_bottles, rounded to six decimals. Excluded from predictors. |
| case_order | Binary | 1 for sales_bottles at least pack, 0 below pack, blank for invalid pack. Classification target. |
| actual_cost | Decimal, USD | Quantity times historical bottle cost, rounded to cents when known. |
| actual_margin | Decimal, USD | Recorded gross sales less actual_cost, before other expenses. |
| reference_cost | Decimal, USD | Quantity times catalog_cost, rounded to cents. Scenario only. |
| reference_margin | Decimal, USD | Recorded gross sales less reference_cost. Scenario only. |
| matched_sales | Decimal, USD | Gross sale only when reference_cost is known. |
| tags | Text | Two comma-separated labels for city and category. The CSV writer quotes this field. |
| row_id | Integer | Row position from 1 to 30,000. Used for fault injection within this snapshot. |

## Secondary files

| Field or group | Type and origin | Meaning |
|---|---|---|
| simulated | Boolean | Always true in simulated_text.csv. No customer statements were collected. |
| sim_rating | Integer | Seed-7 draw from 1 through 5 inclusive. |
| sim_comment | Text | One of two scripted phrases for the assigned rating. |
| clean_comment | Text | Lowercase phrase with characters outside a–z and spaces removed. |
| sentiment | Text | Negative for 1–2, neutral for 3 and positive for 4–5. This label comes from the rating. |
| category_mean | Numeric | Mean simulated rating for that category, rounded to four decimals. |
| load_data | Timestamp, UTC | When the warehouse tables were prepared. Each reload generates a new value. |
| latest_store_city, latest_category_name | Text | Most recent observed city per store or category per item in the 500-row warehouse exercise. |
| tag | Text | One uppercased answer after splitting the two labels into separate rows. |
| rows, positive_lines, return_lines | Integer counts | Population rows in the date range, eligible positive records and negative-quantity rows respectively. |
| bottles, sales_cents | Integer totals | Eligible population quantity and sales in cents. Divide cents by 100 once for USD. |
| with_cost, with_price | Integer counts | Rows with historical cost or selling price in the population summary. |
| prediction | Numeric | A bottle estimate for linear regression or class 0 or 1 for either classifier. Join by line_id. |
| fn_rate | Proportion | Missed case lines divided by observed case lines for a group. Undefined with no positives. |

When calculating a historical margin percentage, divide the sum of actual_margin by sales_dollars on the same costed rows. A catalog-based margin is a scenario using later prices. It cannot reconstruct historical profit. Monthly results from the fixed sample assign the same number of observations to every month. Use population_monthly.csv for sales totals or a volume trend.
