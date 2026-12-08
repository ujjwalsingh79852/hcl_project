-- =============================================================================
-- 05_reconciliation_checks.sql
-- Automated QA assertions inside Oracle SQL
-- =============================================================================

-- Check 1: Staging vs Fact + Quarantine Row Count & Net Sales Variance
WITH stg_valid AS (
    SELECT
        COUNT(*) AS valid_stg_rows,
        ROUND(SUM(TO_NUMBER(sales_amount_str DEFAULT 0 ON CONVERSION ERROR)), 2) AS valid_stg_sales
    FROM STG_SALES_RAW
    WHERE order_id IS NOT NULL
      AND product_id IS NOT NULL
      AND REGEXP_LIKE(TRIM(order_date_str), '^\d{4}-\d{2}-\d{2}$')
      AND INITCAP(TRIM(region)) IN ('Central','East','South','West')
),
fact_tot AS (
    SELECT
        COUNT(*) AS fact_rows,
        ROUND(SUM(sales_amount), 2) AS fact_sales
    FROM FACT_SALES
)
SELECT
    s.valid_stg_rows,
    f.fact_rows,
    s.valid_stg_sales,
    f.fact_sales,
    ROUND(ABS(f.fact_sales - s.valid_stg_sales) / NULLIF(ABS(s.valid_stg_sales), 0) * 100, 6) AS variance_pct,
    CASE
        WHEN ABS(f.fact_sales - s.valid_stg_sales) / NULLIF(ABS(s.valid_stg_sales), 0) * 100 <= 0.10
        THEN 'PASS (<= 0.1%)'
        ELSE 'FAIL (> 0.1%)'
    END AS reconciliation_status
FROM stg_valid s CROSS JOIN fact_tot f;

-- Check 2: Region Slicer Completeness (Must equal FACT_SALES total)
SELECT
    r.region,
    COUNT(*) AS line_count,
    ROUND(SUM(f.sales_amount), 2) AS region_net_sales
FROM FACT_SALES f
JOIN DIM_REGION r ON f.region_key = r.region_key
GROUP BY r.region
ORDER BY r.region;

-- Check 3: Orphan Foreign Key Check (Expected 0 rows)
SELECT COUNT(*) AS orphan_fk_count
FROM FACT_SALES f
LEFT JOIN DIM_DATE d     ON f.date_key = d.date_key
LEFT JOIN DIM_PRODUCT p  ON f.product_key = p.product_key
LEFT JOIN DIM_CUSTOMER c ON f.customer_key = c.customer_key
LEFT JOIN DIM_REGION r   ON f.region_key = r.region_key
WHERE d.date_key IS NULL OR p.product_key IS NULL OR c.customer_key IS NULL OR r.region_key IS NULL;
