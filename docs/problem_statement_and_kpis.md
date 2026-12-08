# Problem Statement & KPI Definitions — Sales Performance Dashboard

## 1. Business Problem Statement

A multi-channel Retail and E-Commerce business operating across four geographic regions (**Central**, **East**, **South**, **West**) lacks a unified, reconciled view of revenue, profitability, product velocity, and return leakage. Currently:

1. **Fragmented Data & Quality Issues**: Raw point-of-sale and e-commerce transaction extracts (sourced in Kaggle Retail Sales CSV format) contain missing identifiers, duplicate order lines, inconsistent date/currency formats, casing mismatches in region names, and unflagged negative sales amounts from returns/adjustments.
2. **Metric Discrepancies**: Finance, Operations, and Merchandising report conflicting revenue totals because ad-hoc spreadsheets apply inconsistent filters for returns and duplicates.
3. **Lack of Drill-Down & Regional Visibility**: Leadership needs an executive-ready **Power BI Dashboard** backed by a governed **Oracle SQL** star schema and an automated **Python (`pandas`)** cleaning pipeline to monitor monthly trends, regional performance, and Top 10 products with provable end-to-end reconciliation (**≤ 0.1% variance** across CSV, Oracle SQL, and Power BI).

---

## 2. Project Objectives & Measurable Acceptance Criteria

| Criterion | Target / Threshold | Verification Method |
|---|---|---|
| **End-to-End Sales Reconciliation** | Total Net Sales in Python, Oracle SQL, and Power BI matches source net sales within **≤ 0.1%** | Automated `reconcile.py` + `05_reconciliation_checks.sql` + Power BI QA Card |
| **Row Count Integrity** | `Raw Rows = Valid Fact Rows + Quarantine Rows + Deduplicated Rows` (100% accounted for) | Pipeline audit JSON + `ERR_SALES_QUARANTINE` |
| **Top 10 Products Accuracy** | Identical Top 10 product ranking and revenue across Python, Oracle SQL (`RANK()`), and Power BI | Cross-tool comparison in `reconcile.py` |
| **Monthly Trend Accuracy** | Exact month-over-month net sales series alignment across all three layers | `VW_PBI_MONTHLY_TREND` vs Python monthly rollup |
| **Dashboard KPIs & Slicers** | At least **5 KPI cards** and **3 slicers** (including **Region** slicer + drill-down) | Power BI specification & DAX test cases |
| **Edge-Case Test Coverage** | Pass automated checks for nulls, duplicate rows, negative amounts, date/format errors, and region slicer | `pytest` suite (`test_cleaning_pipeline.py`) |

---

## 3. Data Source Contract (Kaggle Retail & E-Commerce Sales CSV)

This project is designed around standard Kaggle Retail / Superstore / E-Commerce transactional CSV datasets (e.g., *Superstore Sales*, *Retail Sales Dataset*, or *Online Retail*) normalized to the following canonical input schema:

| Source Column | Expected Type | Nullable? | Handling Rule |
|---|---|---|---|
| `order_id` | String | No | Rows with null/blank `order_id` are quarantined |
| `order_date` | Date | No | Multi-format parser (`YYYY-MM-DD`, `MM/DD/YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`); invalid dates quarantined |
| `ship_date` | Date | Yes | Parsed with same rules; if `< order_date`, flagged in DQ log |
| `customer_id` | String | No | Null `customer_id` replaced with `'UNKNOWN_CUST'` or quarantined per strict mode (default: `'UNKNOWN_CUST'` + DQ flag if other fields valid) |
| `customer_segment` | String | Yes | Standardized (`Consumer`, `Corporate`, `Home Office`); default `'Unknown'` |
| `channel` | String | Yes | Standardized (`E-Commerce`, `Retail Store`); default `'E-Commerce'` |
| `region` | String | No | Trimmed & title-cased (`Central`, `East`, `South`, `West`); null/unmapped quarantined or mapped to `'Unassigned'` |
| `country` / `state` / `city` | String | Yes | Trimmed, title-cased for geographic drill-down |
| `product_id` | String | No | Rows with null/blank `product_id` are quarantined |
| `product_name` | String | No | Trimmed; fallback to `'Product ' + product_id` if blank |
| `category` | String | No | Standardized (`Technology`, `Furniture`, `Office Supplies`, `Apparel`, etc.) |
| `sub_category` | String | Yes | Standardized; fallback `'General'` |
| `quantity` | Integer | No | Must be `> 0` for normal sales; `<= 0` quarantined unless flagged as return |
| `unit_price` | Decimal(12,2) | No | Currency symbols (`$`, `,`) stripped; `< 0` quarantined |
| `discount_pct` | Decimal(5,4) | Yes | Clamped/validated between `0.0` and `1.0`; null -> `0.0` |
| `sales_amount` | Decimal(14,2) | No | Currency symbols stripped; negative amounts classified via `is_return_flag` (valid return vs corrupt negative if `quantity > 0` and `sales_amount < 0` -> quarantined) |
| `profit_amount` | Decimal(14,2) | Yes | Currency symbols stripped; null estimated or set `0.00` with DQ flag |

---

## 4. Formal KPI Definitions

> [!IMPORTANT]
> Every KPI below has one canonical definition shared identically across Python (`pandas`), Oracle SQL (`VW_PBI_*`), and Power BI (`dax_measures.dax`).

### KPI 1: Total Net Sales (`Total Net Sales`)
- **Business Question**: How much net revenue did the business generate after accounting for valid returns/adjustments?
- **Formula**: $\text{Total Net Sales} = \sum \text{sales\_amount}$ (over all reconciled `FACT_SALES` rows where `dq_status = 'VALID'` or `'RETURN_ADJUSTED'`)
- **Oracle SQL**: `SUM(f.sales_amount)`
- **DAX**: `SUM(FACT_SALES[sales_amount])`
- **Format**: Currency (`$#,##0.00`)
- **Reconciliation Rule**: Must match cleaned source total within **0.1%**.

### KPI 2: Total Orders (`Total Orders`)
- **Business Question**: How many distinct customer orders were placed?
- **Formula**: $\text{Total Orders} = \text{COUNT(DISTINCT order\_id)}$ (excluding quarantined rows)
- **Oracle SQL**: `COUNT(DISTINCT f.order_id)`
- **DAX**: `DISTINCTCOUNT(FACT_SALES[order_id])`
- **Format**: Whole Number (`#,##0`)

### KPI 3: Average Order Value (`AOV`)
- **Business Question**: What is the average revenue generated per distinct order?
- **Formula**: $\text{AOV} = \frac{\text{Total Net Sales}}{\text{Total Orders}}$
- **Oracle SQL**: `SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0)`
- **DAX**: `DIVIDE([Total Net Sales], [Total Orders], 0)`
- **Format**: Currency (`$#,##0.00`)

### KPI 4: Total Profit & Profit Margin % (`Total Profit`, `Profit Margin %`)
- **Business Question**: How much gross profit is retained, and what percentage of net sales converts to profit?
- **Formula**:
  - $\text{Total Profit} = \sum \text{profit\_amount}$
  - $\text{Profit Margin \%} = \frac{\text{Total Profit}}{\text{Total Net Sales}} \times 100$
- **Oracle SQL**: `SUM(f.profit_amount)` and `ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2)`
- **DAX**: `DIVIDE([Total Profit], [Total Net Sales], 0)`
- **Format**: Currency (`$#,##0.00`) / Percentage (`0.00%`)

### KPI 5: Month-over-Month Sales Growth % (`MoM Sales Growth %`)
- **Business Question**: Is revenue accelerating or decelerating compared to the prior calendar month?
- **Formula**: $\text{MoM Growth \%} = \frac{\text{Sales}_t - \text{Sales}_{t-1}}{\text{Sales}_{t-1}} \times 100$
- **Oracle SQL**: `(monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month)) / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_month), 0)`
- **DAX**: `VAR PrevMonth = CALCULATE([Total Net Sales], DATEADD(DIM_DATE[full_date], -1, MONTH)) RETURN DIVIDE([Total Net Sales] - PrevMonth, PrevMonth)`
- **Format**: Percentage (`+0.0%;-0.0%;0.0%`)

### KPI 6 (Supporting): Total Units Sold (`Units Sold`)
- **Formula**: $\sum \text{quantity}$
- **Format**: Whole Number (`#,##0`)

### KPI 7 (Supporting): Return / Negative Adjustment Rate % (`Return Rate %`)
- **Business Question**: What share of gross positive sales is offset by negative return/refund transactions?
- **Formula**: $\text{Return Rate \%} = \frac{|\sum \text{sales\_amount}_{\text{return}}|}{\sum \text{sales\_amount}_{\text{gross\_positive}}} \times 100$
- **Format**: Percentage (`0.00%`)

---

## 5. Slicer & Drill-Down Specification

1. **Region Slicer** (`DIM_REGION[region]`): `Central`, `East`, `South`, `West` (Single/Multi-select, cross-filters all KPI cards, trend chart, and Top 10 products).
2. **Date Hierarchy Slicer** (`DIM_DATE[year]` -> `quarter_name` -> `month_name`): Enables YoY/QoQ/MoM slicing.
3. **Product Category Slicer** (`DIM_PRODUCT[category]` -> `sub_category`): Paired with visual drill-down on the Category/Product chart.
4. **Sales Channel / Segment Slicer** (`FACT_SALES[channel]` and `DIM_CUSTOMER[customer_segment]`): Separates E-Commerce vs Retail Store performance.
