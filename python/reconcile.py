"""Three-way reconciliation engine across Raw/Cleaned CSV, SQLite/Oracle SQL, and Power BI targets."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sqlite3
from typing import Any

import pandas as pd

from config import PROCESSED_DATA_DIR, SALES_RECONCILIATION_TOLERANCE_PCT


def compute_variance_pct(actual: float, baseline: float) -> float:
    """Compute absolute percentage variance relative to baseline."""
    if baseline == 0:
        return 0.0 if actual == 0 else 100.0
    return abs(actual - baseline) / abs(baseline) * 100.0


def load_into_sqlite_mirror(processed_dir: Path) -> sqlite3.Connection:
    """Load star-schema CSVs into an in-memory SQLite mirror to verify SQL joins/windows."""
    conn = sqlite3.connect(":memory:")
    for name in ("dim_date", "dim_product", "dim_customer", "dim_region", "fact_sales"):
        df = pd.read_csv(processed_dir / f"{name}.csv")
        df.to_sql(name, conn, index=False, if_exists="replace")
    return conn


def query_oracle_reconciliation(dsn: str, user: str, password: str) -> dict[str, Any]:
    """Query live Oracle DB views when ORACLE_DSN credentials are supplied."""
    import oracledb  # Lazy import so offline runs without Oracle driver work cleanly

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        kpi_df = pd.read_sql("SELECT * FROM VW_PBI_KPI_SUMMARY", conn)
        top10_df = pd.read_sql("SELECT product_id, total_sales, sales_rank FROM VW_PBI_TOP10_PRODUCTS ORDER BY sales_rank", conn)
        monthly_df = pd.read_sql("SELECT year_month, monthly_sales FROM VW_PBI_MONTHLY_TREND ORDER BY year_month", conn)
        region_df = pd.read_sql(
            """
            SELECT r.region, ROUND(SUM(f.sales_amount), 2) AS region_sales
            FROM FACT_SALES f
            JOIN DIM_REGION r ON f.region_key = r.region_key
            GROUP BY r.region
            ORDER BY r.region
            """,
            conn,
        )
    return {
        "row_count": int(kpi_df.iloc[0]["TOTAL_LINES"]),
        "total_net_sales": round(float(kpi_df.iloc[0]["TOTAL_NET_SALES"]), 2),
        "top10_products": top10_df.to_dict(orient="records"),
        "monthly_trend": monthly_df.to_dict(orient="records"),
        "region_sales": dict(zip(region_df["REGION"], region_df["REGION_SALES"])),
    }


def query_sqlite_mirror(conn: sqlite3.Connection) -> dict[str, Any]:
    """Run identical star-schema aggregation SQL against SQLite mirror."""
    kpi_row = pd.read_sql(
        "SELECT COUNT(*) AS total_lines, ROUND(SUM(sales_amount), 2) AS total_net_sales FROM fact_sales",
        conn,
    ).iloc[0]

    top10_df = pd.read_sql(
        """
        SELECT p.product_id,
               ROUND(SUM(f.sales_amount), 2) AS total_sales,
               RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) AS sales_rank
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.product_id
        ORDER BY sales_rank
        LIMIT 10
        """,
        conn,
    )

    monthly_df = pd.read_sql(
        """
        SELECT d.year_month,
               ROUND(SUM(f.sales_amount), 2) AS monthly_sales
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        GROUP BY d.year_month
        ORDER BY d.year_month
        """,
        conn,
    )

    region_df = pd.read_sql(
        """
        SELECT r.region,
               ROUND(SUM(f.sales_amount), 2) AS region_sales
        FROM fact_sales f
        JOIN dim_region r ON f.region_key = r.region_key
        GROUP BY r.region
        ORDER BY r.region
        """,
        conn,
    )

    return {
        "row_count": int(kpi_row["total_lines"]),
        "total_net_sales": round(float(kpi_row["total_net_sales"]), 2),
        "top10_products": top10_df.to_dict(orient="records"),
        "monthly_trend": monthly_df.to_dict(orient="records"),
        "region_sales": dict(zip(region_df["region"], region_df["region_sales"])),
    }


def reconcile(processed_dir: Path, pbi_total_sales: float | None = None, pbi_row_count: int | None = None) -> dict[str, Any]:
    """Reconcile Python cleaned outputs against SQL (Oracle or SQLite mirror) and optional Power BI totals."""
    flat_df = pd.read_csv(processed_dir / "cleaned_sales_flat.csv")
    flat_df["year_month"] = pd.to_datetime(flat_df["order_date"]).dt.strftime("%Y-%m")

    py_row_count = len(flat_df)
    py_total_sales = round(float(flat_df["sales_amount"].sum()), 2)
    py_top10 = (
        flat_df.groupby("product_id", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=False)
        .head(10)
    )
    py_top10_ids = py_top10["product_id"].tolist()
    py_monthly = (
        flat_df.groupby("year_month", as_index=False)["sales_amount"]
        .sum()
        .sort_values("year_month")
    )

    oracle_dsn = os.getenv("ORACLE_DSN")
    oracle_user = os.getenv("ORACLE_USER")
    oracle_pwd = os.getenv("ORACLE_PASSWORD")

    if oracle_dsn and oracle_user and oracle_pwd:
        sql_mode = "oracle"
        sql_metrics = query_oracle_reconciliation(oracle_dsn, oracle_user, oracle_pwd)
    else:
        sql_mode = "sqlite_mirror"
        conn = load_into_sqlite_mirror(processed_dir)
        sql_metrics = query_sqlite_mirror(conn)
        conn.close()

    sql_sales_var = compute_variance_pct(sql_metrics["total_net_sales"], py_total_sales)
    sql_top10_ids = [row.get("product_id") or row.get("PRODUCT_ID") for row in sql_metrics["top10_products"]]

    sql_monthly_map = {
        (row.get("year_month") or row.get("YEAR_MONTH")): round(
            float(row.get("monthly_sales") or row.get("MONTHLY_SALES")), 2
        )
        for row in sql_metrics["monthly_trend"]
    }
    py_monthly_map = {
        row["year_month"]: round(float(row["sales_amount"]), 2) for _, row in py_monthly.iterrows()
    }

    report = {
        "sql_engine_checked": sql_mode,
        "tolerance_pct": SALES_RECONCILIATION_TOLERANCE_PCT,
        "python_row_count": py_row_count,
        "sql_row_count": sql_metrics["row_count"],
        "row_count_match": py_row_count == sql_metrics["row_count"],
        "python_total_net_sales": py_total_sales,
        "sql_total_net_sales": sql_metrics["total_net_sales"],
        "sql_sales_variance_pct": round(sql_sales_var, 6),
        "sql_within_tolerance": sql_sales_var <= SALES_RECONCILIATION_TOLERANCE_PCT,
        "top10_products_match": py_top10_ids == sql_top10_ids,
        "monthly_trend_match": py_monthly_map == sql_monthly_map,
        "region_sales_breakdown": sql_metrics["region_sales"],
    }

    if pbi_total_sales is not None:
        pbi_var = compute_variance_pct(pbi_total_sales, py_total_sales)
        report["powerbi_total_net_sales"] = round(pbi_total_sales, 2)
        report["powerbi_sales_variance_pct"] = round(pbi_var, 6)
        report["powerbi_within_tolerance"] = pbi_var <= SALES_RECONCILIATION_TOLERANCE_PCT
    if pbi_row_count is not None:
        report["powerbi_row_count"] = pbi_row_count
        report["powerbi_row_count_match"] = pbi_row_count == py_row_count

    out_path = processed_dir / "reconciliation_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile Python cleaned data with SQL and Power BI.")
    parser.add_argument("--processed-dir", type=Path, default=PROCESSED_DATA_DIR)
    parser.add_argument("--pbi-total-sales", type=float, default=None, help="Observed Power BI Total Net Sales.")
    parser.add_argument("--pbi-row-count", type=int, default=None, help="Observed Power BI FACT_SALES row count.")
    args = parser.parse_args()

    result = reconcile(args.processed_dir, args.pbi_total_sales, args.pbi_row_count)
    print(json.dumps(result, indent=2))
    if not (result["row_count_match"] and result["sql_within_tolerance"] and result["top10_products_match"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
