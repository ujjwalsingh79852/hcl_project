-- =============================================================================
-- 04_views_for_powerbi.sql
-- Governed Oracle Reporting Views consumed by Power BI
-- =============================================================================

-- 1. Denormalized Star View (Optional direct import alternative to 5 star tables)
CREATE OR REPLACE VIEW VW_PBI_SALES_STAR AS
SELECT
    f.sales_key,
    f.order_id,
    d.date_key,
    d.full_date          AS order_date,
    d.year_num,
    d.quarter_name,
    d.month_num,
    d.month_name,
    d.year_month,
    p.product_key,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    c.customer_key,
    c.customer_id,
    c.customer_segment,
    r.region_key,
    r.region,
    r.country,
    r.state_name,
    r.city,
    r.region_manager,
    f.channel,
    f.quantity,
    f.unit_price,
    f.discount_pct,
    f.sales_amount,
    f.profit_amount,
    f.is_return_flag,
    f.dq_status
FROM FACT_SALES f
JOIN DIM_DATE d     ON f.date_key = d.date_key
JOIN DIM_PRODUCT p  ON f.product_key = p.product_key
JOIN DIM_CUSTOMER c ON f.customer_key = c.customer_key
JOIN DIM_REGION r   ON f.region_key = r.region_key;

-- 2. Executive KPI Summary View
CREATE OR REPLACE VIEW VW_PBI_KPI_SUMMARY AS
SELECT
    COUNT(*) AS total_lines,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(sales_amount), 2) AS total_net_sales,
    ROUND(SUM(profit_amount), 2) AS total_profit,
    ROUND(SUM(profit_amount) / NULLIF(SUM(sales_amount), 0) * 100, 2) AS profit_margin_pct,
    ROUND(SUM(sales_amount) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(
        ABS(SUM(CASE WHEN is_return_flag = 'Y' THEN sales_amount ELSE 0 END))
        / NULLIF(SUM(CASE WHEN sales_amount > 0 THEN sales_amount ELSE 0 END), 0) * 100,
        2
    ) AS return_rate_pct
FROM FACT_SALES;

-- 3. Monthly Trend View (Power BI Line Chart & MoM Validation)
CREATE OR REPLACE VIEW VW_PBI_MONTHLY_TREND AS
WITH m AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        COUNT(DISTINCT f.order_id)     AS monthly_orders,
        ROUND(SUM(f.sales_amount), 2)  AS monthly_sales,
        ROUND(SUM(f.profit_amount), 2) AS monthly_profit
    FROM FACT_SALES f
    JOIN DIM_DATE d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_num,
    month_num,
    year_month,
    monthly_orders,
    monthly_sales,
    monthly_profit,
    LAG(monthly_sales) OVER (ORDER BY year_month) AS prev_month_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct
FROM m;

-- 4. Top 10 Products View
CREATE OR REPLACE VIEW VW_PBI_TOP10_PRODUCTS AS
SELECT *
FROM (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.sub_category,
        SUM(f.quantity) AS units_sold,
        ROUND(SUM(f.sales_amount), 2) AS total_sales,
        ROUND(SUM(f.profit_amount), 2) AS total_profit,
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) AS sales_rank
    FROM FACT_SALES f
    JOIN DIM_PRODUCT p ON f.product_key = p.product_key
    GROUP BY p.product_id, p.product_name, p.category, p.sub_category
)
WHERE sales_rank <= 10;

-- 5. Reconciliation Audit View (Staging vs Fact vs Quarantine)
CREATE OR REPLACE VIEW VW_PBI_RECONCILIATION AS
SELECT
    (SELECT COUNT(*) FROM STG_SALES_RAW) AS stg_row_count,
    (SELECT COUNT(*) FROM FACT_SALES) AS fact_row_count,
    (SELECT COUNT(*) FROM ERR_SALES_QUARANTINE) AS quarantine_row_count,
    (SELECT ROUND(SUM(sales_amount), 2) FROM FACT_SALES) AS fact_total_net_sales
FROM DUAL;
