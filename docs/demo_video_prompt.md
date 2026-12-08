# Demo Video Prompt for Antigravity — Sales Performance Dashboard

Use this prompt and storyboard to produce a crisp **90-second portfolio / stakeholder demo video** showcasing the end-to-end **Sales Performance Dashboard** (Python `pandas` -> Oracle SQL Star Schema -> Power BI).

---

## 1. AI Video / Antigravity Production Prompt (Copy-Paste Ready)

> **Prompt:**
> Create a sleek, modern 90-second technical portfolio demo video titled **"Sales Performance Dashboard — End-to-End Retail & E-Commerce Analytics"**. Use a clean dark-slate and teal executive aesthetic (`#0F172A`, `#0F766E`, `#F8FAFC`). Show a seamless 4-act workflow:
> 1. **Act 1 (0:00–0:20) — Raw Data Chaos to Clean Star Schema**: Show a messy Kaggle Retail Sales CSV containing highlighted anomalies (null IDs, duplicate rows, negative prices, mixed date formats `03/14/2025` vs `14-Mar-2025`, and region typos like `" east "`), flowing into a Python `pandas` cleaning script (`clean_sales_data.py`) and `pytest` passing 6/6 edge-case tests.
> 2. **Act 2 (0:20–0:40) — Oracle SQL Star Schema & Window Analytics**: Animate an ER Star-Schema diagram (`FACT_SALES` surrounded by `DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`) and highlight Oracle SQL `MERGE`, `GROUP BY ROLLUP`, `RANK() OVER`, and `LAG()` queries powering governed BI views (`VW_PBI_*`).
> 3. **Act 3 (0:40–1:10) — Interactive Power BI Dashboard**: Display a crisp Power BI executive dashboard with 6 KPI cards (Total Net Sales, Total Orders, Average Order Value, Total Profit, MoM Sales Growth %, Return Rate %), interactive Region (`Central`, `East`, `South`, `West`), Date, Category, and Channel slicers. Animate clicking **"East"** in the Region slicer and drilling down from **Region -> State -> City** and **Category -> Sub-Category -> Top 10 Products**, plus smooth monthly trend lines.
> 4. **Act 4 (1:10–1:30) — Three-Way Reconciliation Proof**: Show a split-screen verification card proving **100% row accounting** and **Total Net Sales variance <= 0.1%** across Source CSV, Oracle SQL (`05_reconciliation_checks.sql`), and Power BI (`PASS <= 0.1%`). End with a clean GitHub repository card and key tech stack badges: `Python (pandas, pytest)` • `Oracle SQL` • `Power BI (DAX, Power Query)`.

---

## 2. Scene-by-Scene Narration & Screen Recording Guide

| Timestamp | Visual On Screen | Voiceover Script |
|---|---|---|
| **0:00 – 0:15** | Title slide + `docs/problem_statement_and_kpis.md` | *"Retail and e-commerce teams lose trust in dashboards when raw CSVs contain duplicates, mixed date formats, unflagged returns, and inconsistent region names. Here is how I built a reconciled, industry-grade Sales Performance Dashboard."* |
| **0:15 – 0:30** | VS Code terminal running `clean_sales_data.py` & `pytest` | *"First, a Python pandas pipeline standardizes multi-format dates and currency strings, separates valid returns from corrupt negative amounts, deduplicates order lines, and quarantines bad records—verified by automated pytest checks."* |
| **0:30 – 0:50** | Mermaid Star Schema + `oracle_sql/03_analytical_queries.sql` | *"Next, the cleaned data loads into an Oracle SQL Star Schema—FACT_SALES joined to four conformed dimensions—with RANK, LAG, and ROLLUP window queries exposed through governed Power BI views."* |
| **0:50 – 1:15** | Power BI Desktop (`Page 1: Executive Sales Performance`) | *"In Power BI, executives track six core KPIs across four interactive slicers. Selecting the East region or drilling down from Category to Sub-Category dynamically updates the monthly trend and Top 10 products."* |
| **1:15 – 1:30** | `reconcile.py` output + Power BI Page 2 (`PASS <= 0.1%`) | *"Finally, an automated reconciliation check proves row counts, Top 10 products, monthly trends, and total net sales match across CSV, Oracle SQL, and Power BI within 0.1%."* |
