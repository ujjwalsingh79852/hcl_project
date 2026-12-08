"""Production pandas cleaning & star-schema builder for Sales Performance Dashboard."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

import numpy as np
import pandas as pd

from config import (
    CANONICAL_CHANNELS,
    CANONICAL_REGIONS,
    CANONICAL_SEGMENTS,
    DATE_FORMATS,
    DEFAULT_RAW_CSV,
    DOCS_DIR,
    PROCESSED_DATA_DIR,
    QUARANTINE_DATA_DIR,
    REGION_MANAGERS,
)


def parse_flexible_date(val: Any) -> pd.Timestamp | pd.NaT:
    """Parse multi-format date strings into pandas Timestamp, returning NaT on failure."""
    if pd.isna(val):
        return pd.NaT
    text = str(val).strip()
    if not text:
        return pd.NaT
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(text, fmt))
        except ValueError:
            continue
    parsed = pd.to_datetime(text, errors="coerce")
    return parsed


def clean_currency_number(val: Any) -> float:
    """Strip currency symbols, commas, and whitespace; return NaN if unparseable."""
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)
    text = str(val).strip()
    if not text:
        return np.nan
    # Handle accounting negatives like ($120.50)
    is_paren_negative = text.startswith("(") and text.endswith(")")
    cleaned = re.sub(r"[$,\s()]", "", text)
    try:
        num = float(cleaned)
        return -abs(num) if is_paren_negative else num
    except ValueError:
        return np.nan


def normalize_region(val: Any) -> str | None:
    """Normalize region strings into the 4 canonical Power BI slicer regions."""
    if pd.isna(val):
        return None
    key = re.sub(r"\s+", " ", str(val).strip().lower())
    return CANONICAL_REGIONS.get(key)


def normalize_mapped_value(val: Any, mapping: dict[str, str], default: str) -> str:
    """Normalize categorical string using lowercase lookup mapping."""
    if pd.isna(val) or not str(val).strip():
        return default
    key = re.sub(r"\s+", " ", str(val).strip().lower())
    return mapping.get(key, str(val).strip().title())


def build_star_schema(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Transform cleaned flat transactions into star-schema dimensions and fact table."""
    # 1. DIM_DATE
    unique_dates = pd.Series(clean_df["order_date"].dropna().unique()).sort_values()
    dim_date = pd.DataFrame({"full_date": pd.to_datetime(unique_dates)})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["quarter_name"] = "Q" + dim_date["quarter_num"].astype(str) + "-" + dim_date["year_num"].astype(str)
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["full_date"].dt.strftime("%Y-%m")
    dim_date["day_of_week"] = dim_date["full_date"].dt.dayofweek + 1
    dim_date["day_name"] = dim_date["full_date"].dt.strftime("%A")
    dim_date["is_weekend"] = np.where(dim_date["day_of_week"] >= 6, "Y", "N")
    dim_date["full_date"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")
    dim_date = dim_date[
        [
            "date_key",
            "full_date",
            "year_num",
            "quarter_num",
            "quarter_name",
            "month_num",
            "month_name",
            "year_month",
            "day_of_week",
            "day_name",
            "is_weekend",
        ]
    ].reset_index(drop=True)

    # 2. DIM_PRODUCT
    dim_product = (
        clean_df.sort_values("order_date")
        .groupby("product_id", as_index=False)
        .agg(
            product_name=("product_name", "last"),
            category=("category", "last"),
            sub_category=("sub_category", "last"),
            standard_price=("unit_price", "median"),
        )
    )
    dim_product["standard_price"] = dim_product["standard_price"].round(2)
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    # 3. DIM_CUSTOMER
    dim_customer = (
        clean_df.sort_values("order_date")
        .groupby("customer_id", as_index=False)
        .agg(
            customer_segment=("customer_segment", "last"),
            first_order_channel=("channel", "first"),
        )
    )
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))

    # 4. DIM_REGION
    dim_region = (
        clean_df[["region", "country", "state_name", "city"]]
        .drop_duplicates()
        .sort_values(["region", "country", "state_name", "city"])
        .reset_index(drop=True)
    )
    dim_region["region_manager"] = dim_region["region"].map(REGION_MANAGERS).fillna("Unassigned")
    dim_region.insert(0, "region_key", range(1, len(dim_region) + 1))

    # 5. FACT_SALES
    fact = clean_df.copy()
    fact["date_key"] = fact["order_date"].dt.strftime("%Y%m%d").astype(int)
    fact = fact.merge(dim_product[["product_key", "product_id"]], on="product_id", how="left")
    fact = fact.merge(dim_customer[["customer_key", "customer_id"]], on="customer_id", how="left")
    fact = fact.merge(
        dim_region[["region_key", "region", "country", "state_name", "city"]],
        on=["region", "country", "state_name", "city"],
        how="left",
    )
    fact.insert(0, "sales_key", range(1, len(fact) + 1))
    fact["order_date"] = fact["order_date"].dt.strftime("%Y-%m-%d")
    fact["ship_date"] = fact["ship_date"].dt.strftime("%Y-%m-%d")

    fact_sales = fact[
        [
            "sales_key",
            "order_id",
            "date_key",
            "product_key",
            "customer_key",
            "region_key",
            "channel",
            "quantity",
            "unit_price",
            "discount_pct",
            "sales_amount",
            "profit_amount",
            "is_return_flag",
            "dq_status",
        ]
    ].copy()

    return {
        "dim_date": dim_date,
        "dim_product": dim_product,
        "dim_customer": dim_customer,
        "dim_region": dim_region,
        "fact_sales": fact_sales,
    }


def clean_sales_dataframe(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean raw retail sales DataFrame, returning (cleaned_df, quarantine_df, metrics)."""
    df = raw_df.copy()
    raw_row_count = len(df)

    # Trim string columns
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
        df[col] = df[col].replace({"": np.nan, "NULL": np.nan, "null": np.nan, "N/A": np.nan})

    # Parse dates and numeric currency fields
    df["order_date_parsed"] = df["order_date"].apply(parse_flexible_date)
    df["ship_date_parsed"] = df["ship_date"].apply(parse_flexible_date) if "ship_date" in df.columns else pd.NaT
    df["unit_price_num"] = df["unit_price"].apply(clean_currency_number)
    df["sales_amount_num"] = df["sales_amount"].apply(clean_currency_number)
    df["profit_amount_num"] = df["profit_amount"].apply(clean_currency_number).fillna(0.0)
    df["quantity_num"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["discount_num"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0.0).clip(0.0, 1.0)

    # Canonicalize region & categoricals
    df["region_clean"] = df["region"].apply(normalize_region)
    df["customer_id_clean"] = df["customer_id"].fillna("UNKNOWN_CUST")
    df["customer_segment_clean"] = df["customer_segment"].apply(
        lambda v: normalize_mapped_value(v, CANONICAL_SEGMENTS, "Consumer")
    )
    df["channel_clean"] = df["channel"].apply(
        lambda v: normalize_mapped_value(v, CANONICAL_CHANNELS, "E-Commerce")
    )
    df["country_clean"] = df.get("country", pd.Series("United States", index=df.index)).fillna("United States")
    df["state_clean"] = df.get("state_name", pd.Series("Unknown", index=df.index)).fillna("Unknown")
    df["city_clean"] = df.get("city", pd.Series("Unknown", index=df.index)).fillna("Unknown")
    df["category_clean"] = df.get("category", pd.Series("General", index=df.index)).fillna("General")
    df["sub_category_clean"] = df.get("sub_category", pd.Series("General", index=df.index)).fillna("General")
    df["product_name_clean"] = df.apply(
        lambda r: r["product_name"] if pd.notna(r.get("product_name")) else f"Product {r.get('product_id', 'Unknown')}",
        axis=1,
    )

    # Evaluate row-level quarantine rules
    reasons: list[str] = []
    for _, row in df.iterrows():
        row_reasons = []
        if pd.isna(row.get("order_id")):
            row_reasons.append("NULL_ORDER_ID")
        if pd.isna(row.get("product_id")):
            row_reasons.append("NULL_PRODUCT_ID")
        if pd.isna(row["order_date_parsed"]):
            row_reasons.append("INVALID_ORDER_DATE")
        if pd.isna(row["region_clean"]):
            row_reasons.append("INVALID_OR_NULL_REGION")
        if pd.isna(row["sales_amount_num"]):
            row_reasons.append("NULL_OR_INVALID_SALES_AMOUNT")
        if pd.isna(row["quantity_num"]) or row["quantity_num"] == 0:
            row_reasons.append("INVALID_QUANTITY")
        if pd.isna(row["unit_price_num"]) or row["unit_price_num"] < 0:
            row_reasons.append("NEGATIVE_OR_NULL_UNIT_PRICE")
        # Corrupt negative: positive quantity paired with negative sales_amount
        if (
            pd.notna(row["quantity_num"])
            and pd.notna(row["sales_amount_num"])
            and row["quantity_num"] > 0
            and row["sales_amount_num"] < 0
        ):
            row_reasons.append("CORRUPT_NEGATIVE_SALES")
        reasons.append(";".join(row_reasons))

    df["error_reason"] = reasons
    quarantine_mask = df["error_reason"] != ""
    quarantine_df = df.loc[quarantine_mask].copy()
    valid_df = df.loc[~quarantine_mask].copy()

    # Deduplicate exact transaction lines on valid rows
    dedup_subset = ["order_id", "product_id", "order_date_parsed", "sales_amount_num", "quantity_num"]
    before_dedup = len(valid_df)
    valid_df = valid_df.drop_duplicates(subset=dedup_subset, keep="first").copy()
    duplicate_rows_removed = before_dedup - len(valid_df)

    # Classify valid returns vs normal sales
    valid_df["is_return_flag"] = np.where(valid_df["sales_amount_num"] < 0, "Y", "N")
    valid_df["dq_status"] = np.where(valid_df["is_return_flag"] == "Y", "RETURN_ADJUSTED", "VALID")

    # Impute missing ship_date safely
    valid_df["ship_date_parsed"] = valid_df["ship_date_parsed"].fillna(valid_df["order_date_parsed"])

    cleaned = pd.DataFrame(
        {
            "order_id": valid_df["order_id"].astype(str),
            "order_date": valid_df["order_date_parsed"],
            "ship_date": valid_df["ship_date_parsed"],
            "customer_id": valid_df["customer_id_clean"].astype(str),
            "customer_segment": valid_df["customer_segment_clean"].astype(str),
            "channel": valid_df["channel_clean"].astype(str),
            "region": valid_df["region_clean"].astype(str),
            "country": valid_df["country_clean"].astype(str),
            "state_name": valid_df["state_clean"].astype(str),
            "city": valid_df["city_clean"].astype(str),
            "product_id": valid_df["product_id"].astype(str),
            "product_name": valid_df["product_name_clean"].astype(str),
            "category": valid_df["category_clean"].astype(str),
            "sub_category": valid_df["sub_category_clean"].astype(str),
            "quantity": valid_df["quantity_num"].astype(int),
            "unit_price": valid_df["unit_price_num"].round(2),
            "discount_pct": valid_df["discount_num"].round(4),
            "sales_amount": valid_df["sales_amount_num"].round(2),
            "profit_amount": valid_df["profit_amount_num"].round(2),
            "is_return_flag": valid_df["is_return_flag"],
            "dq_status": valid_df["dq_status"],
        }
    ).reset_index(drop=True)

    metrics = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_row_count": int(raw_row_count),
        "quarantine_row_count": int(len(quarantine_df)),
        "duplicate_rows_removed": int(duplicate_rows_removed),
        "cleaned_row_count": int(len(cleaned)),
        "row_accounting_balanced": bool(
            raw_row_count == len(cleaned) + duplicate_rows_removed + len(quarantine_df)
        ),
        "total_net_sales": round(float(cleaned["sales_amount"].sum()), 2),
        "gross_positive_sales": round(float(cleaned.loc[cleaned["sales_amount"] > 0, "sales_amount"].sum()), 2),
        "return_sales_amount": round(float(cleaned.loc[cleaned["sales_amount"] < 0, "sales_amount"].sum()), 2),
        "total_profit": round(float(cleaned["profit_amount"].sum()), 2),
        "total_orders": int(cleaned["order_id"].nunique()),
        "total_quantity": int(cleaned["quantity"].sum()),
        "return_line_count": int((cleaned["is_return_flag"] == "Y").sum()),
        "null_customer_imputed_count": int(raw_df["customer_id"].isna().sum()) if "customer_id" in raw_df.columns else 0,
        "quarantine_breakdown": quarantine_df["error_reason"].value_counts().to_dict(),
        "sales_by_region": cleaned.groupby("region")["sales_amount"].sum().round(2).to_dict(),
    }

    return cleaned, quarantine_df, metrics


def run_pipeline(input_csv: Path, output_dir: Path, quarantine_dir: Path) -> dict[str, Any]:
    """Execute full CSV -> clean -> star-schema -> DQ report pipeline."""
    raw_df = pd.read_csv(input_csv, dtype=str, keep_default_na=True)
    cleaned_df, quarantine_df, metrics = clean_sales_dataframe(raw_df)
    star_tables = build_star_schema(cleaned_df)

    output_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    cleaned_df.assign(
        order_date=cleaned_df["order_date"].dt.strftime("%Y-%m-%d"),
        ship_date=cleaned_df["ship_date"].dt.strftime("%Y-%m-%d"),
    ).to_csv(output_dir / "cleaned_sales_flat.csv", index=False)

    for table_name, table_df in star_tables.items():
        table_df.to_csv(output_dir / f"{table_name}.csv", index=False)

    quarantine_df.to_csv(quarantine_dir / "quarantined_sales_rows.csv", index=False)

    summary_path = output_dir / "data_quality_summary.json"
    summary_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(
        f"ETL Complete | Raw: {metrics['raw_row_count']} | "
        f"Cleaned: {metrics['cleaned_row_count']} | "
        f"Duplicates Dropped: {metrics['duplicate_rows_removed']} | "
        f"Quarantined: {metrics['quarantine_row_count']} | "
        f"Total Net Sales: ${metrics['total_net_sales']:,.2f}"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean Kaggle retail sales CSV into star-schema CSVs.")
    parser.add_argument("--input", type=Path, default=DEFAULT_RAW_CSV, help="Path to raw Kaggle CSV.")
    parser.add_argument("--output-dir", type=Path, default=PROCESSED_DATA_DIR, help="Output directory for cleaned CSVs.")
    parser.add_argument(
        "--quarantine-dir",
        type=Path,
        default=QUARANTINE_DATA_DIR,
        help="Output directory for quarantined rows.",
    )
    args = parser.parse_args()
    run_pipeline(args.input, args.output_dir, args.quarantine_dir)


if __name__ == "__main__":
    main()
