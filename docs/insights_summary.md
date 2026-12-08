# Executive Insights Summary — Sales Performance Dashboard

> [!NOTE]
> This document defines the executive analytical readout structure for the **Sales Performance Dashboard**. Once you execute `clean_sales_data.py`, `oracle_sql/03_analytical_queries.sql`, and open the Power BI workbook against your target Kaggle Retail Sales CSV, record the observed figures in the placeholder slots below.

---

## 1. Executive Analytical Framework

### A. Revenue & Profitability Health
- **Total Net Sales & Margin**: Evaluate `[Total Net Sales]` alongside `[Profit Margin %]` to identify whether top-line growth is driven by high-margin **Technology** / **Office Supplies** items or heavily discounted **Furniture** lines.
- **Average Order Value (AOV)**: Compare `[Average Order Value]` across `E-Commerce` vs `Retail Store` channels (`FACT_SALES[channel]`) to spot basket-size expansion opportunities.

### B. Regional Performance & Slicer Diagnostics (`Central`, `East`, `South`, `West`)
- **Regional Concentration**: Use the **Region Slicer** and `oracle_sql/03_analytical_queries.sql` (`ROLLUP(r.region, f.channel)`) to quantify each region's share of revenue and profit.
- **Regional Product Mix**: Query #5 (`RANK() OVER (PARTITION BY r.region ...)`) highlights the Top 3 products per region, exposing regional demand differences for localized inventory allocation.

### C. Monthly Trend & Seasonality (`MoM Sales Growth %`)
- **Seasonality Peaks**: Inspect `VW_PBI_MONTHLY_TREND` and the Power BI Monthly Trend line chart (`rolling_3m_avg_sales` vs `monthly_sales`) to isolate Q4 retail spikes and post-holiday Q1 dips.
- **MoM Inflection Points**: Flag any month where `MoM Sales Growth % < -10%` and cross-filter by `Category` and `Region` to diagnose whether declines stem from lower order volume or elevated returns.

### D. Top 10 Products & Return Leakage
- **Pareto Revenue Drivers**: Verify the **Top 10 Products** contribution (`pct_of_total_sales` via `SUM() OVER ()`) to ensure hero SKUs maintain positive margin after discounts.
- **Return Rate Monitoring**: Track `[Return Rate %]` (`is_return_flag = 'Y'`) by sub-category; high-return SKUs in Furniture or Technology indicate packaging, sizing, or expectation gaps.

---

## 2. Executive Summary Template (Fill After Running Your Dataset)

| Dimension | Metric / Finding | Source Verification Query |
|---|---|---|
| **Overall Revenue** | Total Net Sales: `$_______` across `_____` orders (`AOV: $_____`) | `VW_PBI_KPI_SUMMARY` |
| **Profitability** | Total Profit: `$_______` (`Profit Margin: ____%`) | `VW_PBI_KPI_SUMMARY` |
| **Top Region** | `_______` region leads with `$_______` (`___%` of net sales) | `03_analytical_queries.sql` (#4) |
| **#1 Hero Product** | `_______` generating `$_______` (`___%` of total revenue) | `VW_PBI_TOP10_PRODUCTS` |
| **Peak Month** | `YYYY-MM` achieved `$_______` (`MoM Growth: +___%`) | `VW_PBI_MONTHLY_TREND` |
| **Data Quality & Trust** | `___` corrupt/duplicate rows isolated; CSV-Oracle-Power BI variance: `0.00%` (`<= 0.1%`) | `reconcile.py` / `05_reconciliation_checks.sql` |

---

## 3. Recommended Business Actions

1. **Protect Margin on High-Discount Categories**: Cap ad-hoc discounts above `15%` in sub-categories where `Profit Margin %` falls below `15%`.
2. **Prioritize Inventory for Top 10 SKUs by Region**: Pre-position safety stock of regional Top 3 SKUs ahead of seasonal peaks identified in the 3-month rolling trend.
3. **Target Return-Rate Outliers**: Audit top-returned SKUs flagged via `is_return_flag = 'Y'` to reduce return leakage below `3.0%`.
4. **Enforce Upstream Validation**: Keep the Python + Oracle `ERR_SALES_QUARANTINE` gate active on daily/weekly CSV drops to maintain `< 0.1%` BI reconciliation drift.
