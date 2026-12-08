# Data Quality Report — Sales Performance Dashboard

## 1. Executive Summary

This report documents the automated data-quality controls enforced across **Python (`pandas`)** (`python/clean_sales_data.py`) and **Oracle SQL** (`oracle_sql/02_load_and_transform.sql`) prior to rendering KPIs in **Power BI**.

Every incoming transaction row from the Kaggle Retail & E-Commerce CSV is deterministically routed into one of three dispositions:
1. **Loaded into `FACT_SALES` (`VALID` / `RETURN_ADJUSTED`)**
2. **Collapsed as an exact duplicate**
3. **Quarantined into `data/quarantine/quarantined_sales_rows.csv` and Oracle `ERR_SALES_QUARANTINE`**

**Row-Accounting Invariant:**
$$\text{Raw Rows} = \text{Cleaned Fact Rows} + \text{Duplicates Removed} + \text{Quarantined Rows}$$

---

## 2. Anomaly Taxonomy & Remediation Controls

| Anomaly Category | Test Case | Detection Rule | Remediation Action | Impact on Total Net Sales |
|---|---|---|---|---|
| **Critical Nulls** | `TC-01` | `order_id IS NULL` OR `product_id IS NULL` OR `sales_amount IS NULL` OR `region IS NULL` | Quarantined with explicit `error_reason` (`NULL_ORDER_ID`, `NULL_PRODUCT_ID`, etc.) | Excluded safely; never silently dropped |
| **Non-Critical Nulls** | `TC-01` | `customer_id IS NULL`, `discount_pct IS NULL`, `profit_amount IS NULL` | Imputed (`'UNKNOWN_CUST'`, `0.0`, `0.00`) so revenue is preserved | Revenue preserved 100% |
| **Exact Duplicate Rows** | `TC-02` | Identical `(order_id, product_id, order_date, sales_amount, quantity)` | Deduplicated via `drop_duplicates(keep='first')` in Python and `ROW_NUMBER()` in Oracle | Prevents double-counting revenue |
| **Valid Returns** | `TC-03` | `quantity < 0` AND `sales_amount < 0` AND `unit_price >= 0` | Retained in `FACT_SALES` with `is_return_flag = 'Y'`, `dq_status = 'RETURN_ADJUSTED'` | Included in **Total Net Sales** & **Return Rate %** |
| **Corrupt Negatives** | `TC-03` | `unit_price < 0` OR (`quantity > 0` AND `sales_amount < 0`) | Quarantined (`NEGATIVE_OR_NULL_UNIT_PRICE` / `CORRUPT_NEGATIVE_SALES`) | Blocked from corrupting margin & net sales |
| **Data Format Errors** | `TC-04` | Mixed dates (`MM/DD/YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`), currency strings (`$1,249.50`), invalid text dates (`NOT_A_DATE`) | Normalized via `parse_flexible_date` & `clean_currency_number`; unparseable dates quarantined (`INVALID_ORDER_DATE`) | Zero silent coercion errors |
| **Region Slicer Noise** | `TC-05` | Trailing whitespace, casing (`" east "`, `"WEST"`), abbreviations (`"Sth"`), unknown zones (`"UnknownZone"`) | Mapped to canonical 4 regions (`Central`, `East`, `South`, `West`); unmapped quarantined (`INVALID_OR_NULL_REGION`) | Region slicer sums equal **100% of Total Net Sales** |

---

## 3. Run-Level Data Quality Scorecard (Populated After Pipeline Execution)

Run the pipeline locally to generate live metrics in `data/processed/data_quality_summary.json` and `data/processed/reconciliation_report.json`:

```powershell
python python/generate_sample_kaggle_data.py
python python/clean_sales_data.py
python python/reconcile.py
```

| Metric | Source Field (`data_quality_summary.json` / `reconciliation_report.json`) | Acceptance Criteria |
|---|---|---|
| Raw Row Count | `raw_row_count` | Baseline input count |
| Cleaned Fact Rows | `cleaned_row_count` | Loaded 1:1 into `FACT_SALES` |
| Exact Duplicates Dropped | `duplicate_rows_removed` | Logged and verified |
| Quarantined Rows | `quarantine_row_count` | 100% have non-empty `error_reason` |
| Row Accounting Balanced | `row_accounting_balanced` | Must be `true` |
| Python vs. SQL Sales Variance | `sql_sales_variance_pct` | **<= 0.10%** |
| Top 10 Products Match | `top10_products_match` | Must be `true` |
| Monthly Trend Match | `monthly_trend_match` | Must be `true` |
