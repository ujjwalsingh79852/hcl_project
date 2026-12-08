# Sales Performance Dashboard (Retail & E-Commerce)

An industry-grade, end-to-end **Retail & E-Commerce Analytics** project integrating **Python (`pandas`, `pytest`)**, **Oracle SQL (Star Schema, Joins, `GROUP BY`, Window Functions, Views)**, and **Power BI (KPI Cards, Regional & Monthly Trends, Drill-Down, Slicers)** with automated three-way reconciliation (**≤ 0.1% variance**).

---

## Architecture Overview

```text
Kaggle Retail Sales CSV (raw)
   │
   ▼
Python pandas ETL (python/clean_sales_data.py)
   ├──► data/quarantine/quarantined_sales_rows.csv   (Null keys, corrupt dates/negatives, unknown regions)
   └──► data/processed/ (cleaned_sales_flat.csv + dim_*.csv + fact_sales.csv)
           │
           ▼
Oracle SQL Warehouse (oracle_sql/)
   ├── 01_ddl_tables.sql          (STG_SALES_RAW, ERR_SALES_QUARANTINE, DIM_*, FACT_SALES)
   ├── 02_load_and_transform.sql  (MERGE dimensions, deduplicated FACT_SALES load)
   ├── 03_analytical_queries.sql  (JOINs, ROLLUP, RANK, DENSE_RANK, LAG, rolling 3M avg)
   ├── 04_views_for_powerbi.sql   (VW_PBI_SALES_STAR, VW_PBI_KPI_SUMMARY, VW_PBI_TOP10_PRODUCTS, ...)
   └── 05_reconciliation_checks.sql
           │
           ▼
Power BI Dashboard (powerbi/)
   ├── 6 KPI Cards + 4 Slicers (Region, Date, Category, Channel)
   ├── Drill-Down (Region -> State -> City; Category -> Sub-Category -> Product)
   └── Page 2: Reconciliation Audit (<= 0.1% variance proof)
```

---

## Measurable Acceptance Criteria & Test Coverage

| Requirement | Implementation | Verification |
|---|---|---|
| **Total Sales Matches Source ≤ 0.1%** | `reconcile.py` + `05_reconciliation_checks.sql` + DAX `[Oracle Source Variance %]` | Automated assertion (`<= 0.10%`) |
| **Top 10 Products & Monthly Trend Correct** | Parity across `pandas`, Oracle `RANK()` / `LAG()`, and Power BI visuals | `reconcile.py` exact comparison |
| **At Least 5 KPIs** | 6 KPI cards: `Total Net Sales`, `Total Orders`, `Average Order Value`, `Total Profit` (`Profit Margin %`), `MoM Sales Growth %`, `Return Rate %` | `powerbi/dax_measures.dax` |
| **At Least 3 Slicers + Drill-Down** | 4 slicers (`Region`, `Date`, `Category/Sub-Category`, `Channel/Segment`) + geo/product drill-down | `powerbi/powerbi_dashboard_spec.md` |
| **Key Edge-Case Test Cases** | Nulls, duplicate rows, negative amounts, date/currency format errors, region slicer normalization | `pytest python/tests/test_cleaning_pipeline.py` |

---

## Repository Structure

```text
sales-performance-dashboard/
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── data_model_star_schema.md
│   ├── reconciliation_and_test_plan.md
│   ├── data_quality_report.md
│   ├── insights_summary.md
│   └── demo_video_prompt.md
├── python/
│   ├── config.py
│   ├── generate_sample_kaggle_data.py
│   ├── clean_sales_data.py
│   ├── reconcile.py
│   ├── requirements.txt
│   ├── notebooks/
│   │   └── 01_retail_sales_eda_and_cleaning.ipynb
│   └── tests/
│       └── test_cleaning_pipeline.py
├── oracle_sql/
│   ├── 01_ddl_tables.sql
│   ├── 02_load_and_transform.sql
│   ├── 03_analytical_queries.sql
│   ├── 04_views_for_powerbi.sql
│   └── 05_reconciliation_checks.sql
├── powerbi/
│   ├── powerbi_dashboard_spec.md
│   ├── dax_measures.dax
│   ├── power_query_m_scripts.pq
│   └── theme_retail_executive.json
├── data/
│   ├── raw/
│   ├── processed/
│   └── quarantine/
└── .gitignore
```

---

## Quickstart Guide

### 1. Python Setup & Cleaning Pipeline
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r python/requirements.txt

# Option A: Place your Kaggle Retail Sales CSV at data/raw/kaggle_retail_sales.csv
# Option B: Generate a Kaggle-format sample dataset with injected edge-case anomalies
python python/generate_sample_kaggle_data.py

# Run cleaning & star-schema export
python python/clean_sales_data.py

# Run automated test suite (all 5 key test cases + 0.1% reconciliation)
pytest -v python/tests/test_cleaning_pipeline.py

# Run SQL mirror / Oracle reconciliation check
python python/reconcile.py
```

### 2. Oracle SQL Execution
1. Run `oracle_sql/01_ddl_tables.sql` in SQLcl / SQL Developer to create staging, quarantine, dimension, and fact tables.
2. Load `data/processed/cleaned_sales_flat.csv` into `STG_SALES_RAW` (using SQL*Loader or SQL Developer Import).
3. Run `oracle_sql/02_load_and_transform.sql` -> `oracle_sql/04_views_for_powerbi.sql`.
4. Run `oracle_sql/03_analytical_queries.sql` and `oracle_sql/05_reconciliation_checks.sql`.
5. *(Optional)* Set `ORACLE_DSN`, `ORACLE_USER`, `ORACLE_PASSWORD` and re-run `python python/reconcile.py` to reconcile directly against live Oracle views.

### 3. Power BI Dashboard (`.pbix`) Assembly
> Note: Power BI `.pbix` binaries must be saved from Power BI Desktop. Follow `powerbi/powerbi_dashboard_spec.md` using `powerbi/power_query_m_scripts.pq`, `powerbi/dax_measures.dax`, and `powerbi/theme_retail_executive.json` to save `powerbi/Sales_Performance_Dashboard.pbix`.

### 4. Push to GitHub
```powershell
git branch -M main
git remote add origin https://github.com/ujjwalsingh79852/sales-performance-dashboard.git
git push -u origin main
```
