-- =============================================================================
-- 03_analytical_queries.sql
-- Oracle Analytical SQL: Joins, GROUP BY, ROLLUP, and Window Functions
-- =============================================================================

-- 1. Executive KPI Summary (Single-row verification)
SELECT
    COUNT(*)                                                        AS total_fact_lines,
    COUNT(DISTINCT f.order_id)                                      AS total_orders,
    SUM(f.quantity)                                                 AS total_units_sold,
    ROUND(SUM(f.sales_amount), 2)                                   AS total_net_sales,
    ROUND(SUM(f.profit_amount), 2)                                  AS total_profit,
    ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2) AS profit_margin_pct,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_order_value,
    ROUND(
        ABS(SUM(CASE WHEN f.is_return_flag = 'Y' THEN f.sales_amount ELSE 0 END))
        / NULLIF(SUM(CASE WHEN f.sales_amount > 0 THEN f.sales_amount ELSE 0 END), 0) * 100,
        2
    ) AS return_rate_pct
FROM FACT_SALES f;

-- 2. Top 10 Products Overall (Window Functions: RANK, DENSE_RANK, Revenue Share %)
SELECT *
FROM (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.sub_category,
        COUNT(DISTINCT f.order_id)                                  AS order_count,
        SUM(f.quantity)                                             AS units_sold,
        ROUND(SUM(f.sales_amount), 2)                               AS total_sales,
        ROUND(SUM(f.profit_amount), 2)                              AS total_profit,
        ROUND(SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER () * 100, 2) AS pct_of_total_sales,
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC)             AS sales_rank,
        DENSE_RANK() OVER (ORDER BY SUM(f.profit_amount) DESC)      AS profit_rank
    FROM FACT_SALES f
    JOIN DIM_PRODUCT p ON f.product_key = p.product_key
    GROUP BY p.product_id, p.product_name, p.category, p.sub_category
)
WHERE sales_rank <= 10
ORDER BY sales_rank;

-- 3. Monthly Sales Trend with MoM Growth %, Cumulative YTD, and 3-Month Rolling Avg
WITH monthly_agg AS (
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
    year_month,
    monthly_orders,
    monthly_sales,
    monthly_profit,
    LAG(monthly_sales) OVER (ORDER BY year_month) AS prev_month_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct,
    ROUND(SUM(monthly_sales) OVER (PARTITION BY year_num ORDER BY month_num), 2) AS ytd_cumulative_sales,
    ROUND(AVG(monthly_sales) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rolling_3m_avg_sales
FROM monthly_agg
ORDER BY year_month;

-- 4. Regional & Channel Performance with ROLLUP Subtotals & Regional Share
SELECT
    NVL(r.region, 'ALL REGIONS')       AS region,
    NVL(f.channel, 'ALL CHANNELS')     AS channel,
    COUNT(DISTINCT f.order_id)         AS total_orders,
    ROUND(SUM(f.sales_amount), 2)      AS total_sales,
    ROUND(SUM(f.profit_amount), 2)     AS total_profit,
    ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2) AS profit_margin_pct
FROM FACT_SALES f
JOIN DIM_REGION r ON f.region_key = r.region_key
GROUP BY ROLLUP(r.region, f.channel)
ORDER BY GROUPING(r.region), r.region, GROUPING(f.channel), f.channel;

-- 5. Top 3 Products per Region (Partitioned Window Function)
SELECT *
FROM (
    SELECT
        r.region,
        p.product_id,
        p.product_name,
        ROUND(SUM(f.sales_amount), 2) AS region_product_sales,
        RANK() OVER (PARTITION BY r.region ORDER BY SUM(f.sales_amount) DESC) AS region_rank
    FROM FACT_SALES f
    JOIN DIM_REGION r  ON f.region_key = r.region_key
    JOIN DIM_PRODUCT p ON f.product_key = p.product_key
    GROUP BY r.region, p.product_id, p.product_name
)
WHERE region_rank <= 3
ORDER BY region, region_rank;
