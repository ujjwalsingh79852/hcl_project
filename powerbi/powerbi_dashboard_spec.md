# Power BI Dashboard Blueprint (`Sales_Performance_Dashboard.pbix`)

> [!NOTE]
> Power BI `.pbix` files are proprietary Microsoft binary/ZIP packages containing an embedded Analysis Services (VertiPaq) data model that must be saved from **Power BI Desktop** on Windows. This directory provides the complete production assets—Power Query M scripts (`power_query_m_scripts.pq`), DAX measure library (`dax_measures.dax`), and custom theme (`theme_retail_executive.json`)—to assemble and save `powerbi/Sales_Performance_Dashboard.pbix` in under 10 minutes.

---

## 1. Data Connection & Star-Schema Model

1. Open **Power BI Desktop** -> **View -> Themes -> Browse for themes** -> select `powerbi/theme_retail_executive.json`.
2. Open **Transform Data -> New Source -> Blank Query -> Advanced Editor** and paste the queries from `powerbi/power_query_m_scripts.pq`:
   - Option A (Recommended for Oracle): Connect via `Oracle.Database` to `FACT_SALES`, `DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`.
   - Option B (Local CSV verification): Connect to `data/processed/fact_sales.csv` and `dim_*.csv`.
3. Verify Model View relationships (`*:1`, Single cross-filter direction):
   - `FACT_SALES[date_key]` -> `DIM_DATE[date_key]`
   - `FACT_SALES[product_key]` -> `DIM_PRODUCT[product_key]`
   - `FACT_SALES[customer_key]` -> `DIM_CUSTOMER[customer_key]`
   - `FACT_SALES[region_key]` -> `DIM_REGION[region_key]`
4. Right-click `DIM_DATE` -> **Mark as date table** -> select `DIM_DATE[full_date]`.
5. Create a dedicated `_Measures` table (`Enter Data` -> blank table named `_Measures`) and add every measure from `powerbi/dax_measures.dax`.

---

## 2. Page 1: Executive Sales Performance (Main Canvas 16:9)

### Top KPI Row (6 KPI Cards — Exceeds >= 5 KPIs Requirement)
| Card # | Measure | Format | Target / Conditional Formatting |
|---|---|---|---|
| 1 | `[Total Net Sales]` | `$#,##0.00` | Primary hero KPI |
| 2 | `[Total Orders]` | `#,##0` | Distinct order count |
| 3 | `[Average Order Value]` | `$#,##0.00` | Net Sales / Total Orders |
| 4 | `[Total Profit]` | `$#,##0.00` | Secondary callout: `[Profit Margin %]` |
| 5 | `[MoM Sales Growth %]` | `+0.0%;-0.0%;0.0%` | Green if `>= 0`, Red if `< 0` |
| 6 | `[Return Rate %]` | `0.00%` | Amber/Red if `> 5.0%` |

### Left / Top Slicer Panel (4 Slicers — Exceeds >= 3 Slicers Requirement)
1. **Region Slicer** (`DIM_REGION[region]`): Tile or Dropdown (`Central`, `East`, `South`, `West`) with **Select All** enabled.
2. **Date Slicer** (`DIM_DATE[year_num]` -> `quarter_name` -> `month_name`): Hierarchical dropdown slicer.
3. **Category & Sub-Category Slicer** (`DIM_PRODUCT[category]` -> `sub_category`): Hierarchical slicer.
4. **Channel / Segment Slicer** (`FACT_SALES[channel]` & `DIM_CUSTOMER[customer_segment]`): Horizontal tile slicer (`E-Commerce` vs `Retail Store`).

### Core Visuals & Drill-Down
1. **Monthly Sales & Profit Trend (Line and Clustered Column / Area Chart)**:
   - X-Axis: `DIM_DATE[year_num]` -> `DIM_DATE[quarter_name]` -> `DIM_DATE[year_month]` (**Drill-down enabled**).
   - Y-Axis: `[Total Net Sales]` (bars or primary line), `[MoM Sales Growth %]` (secondary line).
2. **Regional Performance & Drill-Down (Clustered Bar / Filled Map)**:
   - Axis / Location Hierarchy: `DIM_REGION[region]` -> `DIM_REGION[state_name]` -> `DIM_REGION[city]` (**Drill-down enabled**).
   - Values: `[Total Net Sales]`, `[Total Profit]`.
   - Tooltip: `[Profit Margin %]`, `[Total Orders]`, `[Average Order Value]`.
3. **Top 10 Products by Net Sales (Horizontal Bar Chart)**:
   - Y-Axis: `DIM_PRODUCT[product_name]`
   - X-Axis: `[Total Net Sales]`
   - Visual-level Filter: `DIM_PRODUCT[product_name]` -> **Top N = 10** by `[Total Net Sales]`.
   - Tooltip: `[Product Sales Rank]`, `[Units Sold]`, `[Profit Margin %]`.
4. **Category -> Sub-Category -> Product Matrix (Drill-Down Table)**:
   - Rows: `DIM_PRODUCT[category]` -> `DIM_PRODUCT[sub_category]` -> `DIM_PRODUCT[product_name]`
   - Values: `[Total Net Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Units Sold]`, `[Return Rate %]`.

---

## 3. Page 2: Data Quality & Reconciliation Audit

Purpose: Proves end-to-end parity with Python and Oracle SQL directly inside the `.pbix`.

1. **Reconciliation KPI Cards**:
   - `[Fact Row Count]`
   - `[Total Net Sales]`
   - `[Oracle Source Variance %]` (using parameter `pOracleBaselineSales`)
   - `[Reconciliation Status]` (`PASS (<= 0.1%)` vs `FAIL`)
2. **Region Reconciliation Table**:
   - Rows: `DIM_REGION[region]`
   - Columns: `[Fact Row Count]`, `[Total Orders]`, `[Total Net Sales]`, `[Total Profit]`, `[Return Line Count]`
   - Compare directly against `oracle_sql/05_reconciliation_checks.sql`.
3. **Return & Adjustment Breakdown**:
   - `FACT_SALES[dq_status]` (`VALID` vs `RETURN_ADJUSTED`) showing gross vs return impact.

---

## 4. Verification Checklist Before Saving `.pbix`

- [ ] Selecting `East` in the **Region Slicer** updates all 6 KPI cards, Monthly Trend, and Top 10 Products.
- [ ] Clicking **Drill Down** on Regional Chart moves cleanly from `Region -> State -> City`.
- [ ] `Total Net Sales` on Page 2 matches `python/reconcile.py` and `VW_PBI_KPI_SUMMARY` within **<= 0.1%**.
- [ ] Save final workbook as `powerbi/Sales_Performance_Dashboard.pbix`.
