-- =============================================================================
-- 02_load_and_transform.sql
-- Loads cleaned/raw staging data into Quarantine, Dimensions, and FACT_SALES
-- =============================================================================
-- NOTE: Load data/processed/cleaned_sales_flat.csv into STG_SALES_RAW using
-- SQL*Loader (sqlldr) or SQL Developer Import Wizard before executing below.
--
-- Example SQL*Loader control file (stg_sales_raw.ctl):
--   OPTIONS (SKIP=1, DIRECT=TRUE)
--   LOAD DATA
--   INFILE '../data/processed/cleaned_sales_flat.csv'
--   INTO TABLE STG_SALES_RAW TRUNCATE
--   FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--   TRAILING NULLCOLS (
--     order_id, order_date_str, ship_date_str, customer_id, customer_segment,
--     channel, region, country, state_name, city, product_id, product_name,
--     category, sub_category, quantity_str, unit_price_str, discount_pct_str,
--     sales_amount_str, profit_amount_str, is_return_flag, dq_status
--   )
-- =============================================================================

-- 1. Quarantine any staging anomalies (defense-in-depth inside Oracle)
INSERT INTO ERR_SALES_QUARANTINE (
    stg_row_id, order_id, product_id, raw_order_date, raw_region, raw_sales_amount, error_reason
)
SELECT
    s.stg_row_id,
    s.order_id,
    s.product_id,
    s.order_date_str,
    s.region,
    s.sales_amount_str,
    TRIM(BOTH ';' FROM
        CASE WHEN s.order_id IS NULL THEN 'NULL_ORDER_ID;' ELSE '' END ||
        CASE WHEN s.product_id IS NULL THEN 'NULL_PRODUCT_ID;' ELSE '' END ||
        CASE WHEN REGEXP_LIKE(TRIM(s.order_date_str), '^\d{4}-\d{2}-\d{2}$') THEN '' ELSE 'INVALID_ORDER_DATE;' END ||
        CASE WHEN INITCAP(TRIM(s.region)) IN ('Central','East','South','West') THEN '' ELSE 'INVALID_OR_NULL_REGION;' END ||
        CASE WHEN TO_NUMBER(REPLACE(REPLACE(s.quantity_str, '$',''), ',','') DEFAULT NULL ON CONVERSION ERROR) > 0
              AND TO_NUMBER(REPLACE(REPLACE(s.sales_amount_str, '$',''), ',','') DEFAULT NULL ON CONVERSION ERROR) < 0
             THEN 'CORRUPT_NEGATIVE_SALES;' ELSE '' END
    ) AS error_reason
FROM STG_SALES_RAW s
WHERE s.order_id IS NULL
   OR s.product_id IS NULL
   OR NOT REGEXP_LIKE(TRIM(s.order_date_str), '^\d{4}-\d{2}-\d{2}$')
   OR INITCAP(TRIM(s.region)) NOT IN ('Central','East','South','West')
   OR (
       TO_NUMBER(REPLACE(REPLACE(s.quantity_str, '$',''), ',','') DEFAULT NULL ON CONVERSION ERROR) > 0
       AND TO_NUMBER(REPLACE(REPLACE(s.sales_amount_str, '$',''), ',','') DEFAULT NULL ON CONVERSION ERROR) < 0
   );

-- 2. Deduplicated valid staging CTE used across MERGE statements
-- Merge DIM_DATE
MERGE INTO DIM_DATE tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'YYYYMMDD')) AS date_key,
        TO_DATE(order_date_str, 'YYYY-MM-DD') AS full_date,
        EXTRACT(YEAR FROM TO_DATE(order_date_str, 'YYYY-MM-DD')) AS year_num,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'Q')) AS quarter_num,
        'Q' || TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'Q') || '-' ||
            TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'YYYY') AS quarter_name,
        EXTRACT(MONTH FROM TO_DATE(order_date_str, 'YYYY-MM-DD')) AS month_num,
        TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'Mon') AS month_name,
        TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'YYYY-MM') AS year_month,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'D')) AS day_of_week,
        TRIM(TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'Day')) AS day_name,
        CASE WHEN TO_CHAR(TO_DATE(order_date_str, 'YYYY-MM-DD'), 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT','SUN')
             THEN 'Y' ELSE 'N' END AS is_weekend
    FROM STG_SALES_RAW
    WHERE REGEXP_LIKE(TRIM(order_date_str), '^\d{4}-\d{2}-\d{2}$')
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, year_num, quarter_num, quarter_name, month_num, month_name, year_month, day_of_week, day_name, is_weekend)
    VALUES (src.date_key, src.full_date, src.year_num, src.quarter_num, src.quarter_name, src.month_num, src.month_name, src.year_month, src.day_of_week, src.day_name, src.is_weekend);

-- 3. Merge DIM_PRODUCT
MERGE INTO DIM_PRODUCT tgt
USING (
    SELECT
        product_id,
        MAX(product_name) AS product_name,
        MAX(category) AS category,
        MAX(sub_category) AS sub_category,
        ROUND(AVG(TO_NUMBER(unit_price_str DEFAULT 0 ON CONVERSION ERROR)), 2) AS standard_price
    FROM STG_SALES_RAW
    WHERE product_id IS NOT NULL
    GROUP BY product_id
) src
ON (tgt.product_id = src.product_id)
WHEN MATCHED THEN
    UPDATE SET tgt.product_name = src.product_name,
               tgt.category = src.category,
               tgt.sub_category = src.sub_category,
               tgt.standard_price = src.standard_price
WHEN NOT MATCHED THEN
    INSERT (product_id, product_name, category, sub_category, standard_price)
    VALUES (src.product_id, src.product_name, src.category, src.sub_category, src.standard_price);

-- 4. Merge DIM_CUSTOMER
MERGE INTO DIM_CUSTOMER tgt
USING (
    SELECT
        NVL(customer_id, 'UNKNOWN_CUST') AS customer_id,
        MAX(NVL(customer_segment, 'Consumer')) AS customer_segment,
        MIN(NVL(channel, 'E-Commerce')) AS first_order_channel
    FROM STG_SALES_RAW
    GROUP BY NVL(customer_id, 'UNKNOWN_CUST')
) src
ON (tgt.customer_id = src.customer_id)
WHEN NOT MATCHED THEN
    INSERT (customer_id, customer_segment, first_order_channel)
    VALUES (src.customer_id, src.customer_segment, src.first_order_channel);

-- 5. Merge DIM_REGION
MERGE INTO DIM_REGION tgt
USING (
    SELECT DISTINCT
        INITCAP(TRIM(region)) AS region,
        NVL(country, 'United States') AS country,
        NVL(state_name, 'Unknown') AS state_name,
        NVL(city, 'Unknown') AS city,
        CASE INITCAP(TRIM(region))
            WHEN 'Central' THEN 'A. Sharma'
            WHEN 'East'    THEN 'M. Chen'
            WHEN 'South'   THEN 'R. Patel'
            WHEN 'West'    THEN 'L. Alvarez'
            ELSE 'Unassigned'
        END AS region_manager
    FROM STG_SALES_RAW
    WHERE INITCAP(TRIM(region)) IN ('Central','East','South','West')
) src
ON (
    tgt.region = src.region AND tgt.country = src.country
    AND tgt.state_name = src.state_name AND tgt.city = src.city
)
WHEN NOT MATCHED THEN
    INSERT (region, country, state_name, city, region_manager)
    VALUES (src.region, src.country, src.state_name, src.city, src.region_manager);

-- 6. Load FACT_SALES (deduplicated & joined to surrogate keys)
TRUNCATE TABLE FACT_SALES;

INSERT /*+ APPEND */ INTO FACT_SALES (
    order_id, date_key, product_key, customer_key, region_key,
    channel, quantity, unit_price, discount_pct, sales_amount, profit_amount,
    is_return_flag, dq_status
)
WITH dedup_stg AS (
    SELECT
        s.*,
        ROW_NUMBER() OVER (
            PARTITION BY s.order_id, s.product_id, s.order_date_str, s.sales_amount_str, s.quantity_str
            ORDER BY s.stg_row_id
        ) AS rn
    FROM STG_SALES_RAW s
    WHERE s.order_id IS NOT NULL
      AND s.product_id IS NOT NULL
      AND REGEXP_LIKE(TRIM(s.order_date_str), '^\d{4}-\d{2}-\d{2}$')
      AND INITCAP(TRIM(s.region)) IN ('Central','East','South','West')
)
SELECT
    d.order_id,
    dt.date_key,
    p.product_key,
    c.customer_key,
    r.region_key,
    NVL(d.channel, 'E-Commerce'),
    TO_NUMBER(d.quantity_str),
    TO_NUMBER(d.unit_price_str),
    NVL(TO_NUMBER(d.discount_pct_str), 0),
    TO_NUMBER(d.sales_amount_str),
    NVL(TO_NUMBER(d.profit_amount_str), 0),
    CASE WHEN TO_NUMBER(d.sales_amount_str) < 0 THEN 'Y' ELSE 'N' END,
    CASE WHEN TO_NUMBER(d.sales_amount_str) < 0 THEN 'RETURN_ADJUSTED' ELSE 'VALID' END
FROM dedup_stg d
JOIN DIM_DATE dt     ON dt.date_key = TO_NUMBER(TO_CHAR(TO_DATE(d.order_date_str, 'YYYY-MM-DD'), 'YYYYMMDD'))
JOIN DIM_PRODUCT p   ON p.product_id = d.product_id
JOIN DIM_CUSTOMER c  ON c.customer_id = NVL(d.customer_id, 'UNKNOWN_CUST')
JOIN DIM_REGION r    ON r.region = INITCAP(TRIM(d.region))
                    AND r.country = NVL(d.country, 'United States')
                    AND r.state_name = NVL(d.state_name, 'Unknown')
                    AND r.city = NVL(d.city, 'Unknown')
WHERE d.rn = 1
  AND NOT (TO_NUMBER(d.quantity_str) > 0 AND TO_NUMBER(d.sales_amount_str) < 0);

COMMIT;
