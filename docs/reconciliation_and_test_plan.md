# Reconciliation Protocol & Key Test Cases

## 1. End-to-End Reconciliation Strategy

To guarantee zero silent data loss or metric drift between **Kaggle CSV -> Python (`pandas`) -> Oracle SQL -> Power BI**, every pipeline run executes a three-way reconciliation check:

$$\text{Variance \%} = \frac{|\text{Target Total Net Sales} - \text{Baseline Total Net Sales}|}{|\text{Baseline Total Net Sales}|} \times 100 \le 0.10\%$$

### Reconciliation Checkpoints
1. **Checkpoint A — Raw CSV vs. Python Cleaned + Quarantine**:
   - `Raw Row Count == Cleaned Fact Rows + Duplicate Rows Dropped + Quarantine Rows`
   - `Raw Valid Net Sales == Cleaned Fact Net Sales` (0.00% variance expected after deterministic cleaning).
2. **Checkpoint B — Python Cleaned CSV vs. Oracle SQL (`FACT_SALES` / `VW_PBI_SALES_STAR`)**:
   - Row count in `FACT_SALES` == row count in `fact_sales.csv`.
   - `SUM(FACT_SALES.sales_amount)` matches `fact_sales.csv` within **0.1%** (target: exact match `0.00%`).
   - Top 10 products by `sales_amount` match in product IDs, rank, and totals.
   - Monthly trend (`year_month`, `monthly_sales`) matches row-for-row.
3. **Checkpoint C — Oracle SQL (`VW_PBI_*`) vs. Power BI Dashboard**:
   - Power BI Card `Total Net Sales` matches `VW_PBI_KPI_SUMMARY.total_net_sales` within **0.1%**.
   - Selecting each value in the **Region Slicer** (`Central`, `East`, `South`, `West`) matches `GROUP BY region` in Oracle SQL.

---

## 2. Key Test Cases Matrix

| Test ID | Test Case | Dirty Input Pattern | Expected Pipeline & Dashboard Behavior | Automated Verification |
|---|---|---|---|---|
| **TC-01** | **Null Values** | Null `order_id`, null `product_id`, null `region`, null `customer_id`, null `discount_pct` | Critical keys (`order_id`, `product_id`, `sales_amount`) routed to `ERR_SALES_QUARANTINE`; non-critical nulls (`customer_id` -> `'UNKNOWN_CUST'`, `discount_pct` -> `0.0`) imputed and logged | `pytest::test_null_handling` |
| **TC-02** | **Duplicate Rows** | Exact duplicate rows (same `order_id`, `product_id`, `order_date`, `sales_amount`) | Exact duplicates collapsed to 1 row; duplicate count recorded in DQ report; multi-item orders with distinct `product_id` preserved | `pytest::test_duplicate_removal` |
| **TC-03** | **Negative Amounts** | (a) Negative `unit_price` or corrupt `sales_amount < 0` with `quantity > 0`; (b) Valid return where `quantity < 0` and `sales_amount < 0` | Corrupt negatives quarantined (`ERR_SALES_QUARANTINE`); valid returns flagged `is_return_flag = 'Y'` and included in net sales + Return Rate KPI | `pytest::test_negative_amounts` |
| **TC-04** | **Data Format Errors** | Mixed dates (`2025/03/14`, `03-14-2025`, `14-Mar-2025`, `invalid_date`), currency strings (`"$1,250.50"`), whitespace | Valid multi-format dates parsed to ISO `YYYY-MM-DD`; currency strings parsed to numeric `DECIMAL(14,2)`; unparseable dates quarantined | `pytest::test_data_format_errors` |
| **TC-05** | **Region Slicer Integrity** | Casing/whitespace/typos (`" east "`, `"WEST"`, `"Central"`, `"Sth"`) | Normalized to canonical 4 regions (`Central`, `East`, `South`, `West`); unmappable regions quarantined; Power BI Region slicer sums equal `Total Net Sales` | `pytest::test_region_slicer_canonicalization` |
| **TC-06** | **0.1% Sales Reconciliation** | Full end-to-end run comparing source baseline vs cleaned fact vs SQL query output | Total sales variance `<= 0.1%`; Top 10 products and monthly trend match 100% | `pytest::test_reconciliation_within_tolerance` |
