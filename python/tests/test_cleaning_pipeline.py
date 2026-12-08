"""Pytest suite covering all 5 key test cases and 0.1% reconciliation criteria."""

from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clean_sales_data import build_star_schema, clean_sales_dataframe, run_pipeline
from config import SALES_RECONCILIATION_TOLERANCE_PCT
from generate_sample_kaggle_data import generate_dataset
from reconcile import reconcile


def _base_row(**overrides) -> dict:
    row = {
        "order_id": "ORD-2025-001",
        "order_date": "2025-03-14",
        "ship_date": "2025-03-16",
        "customer_id": "CUST-1001",
        "customer_segment": "Consumer",
        "channel": "E-Commerce",
        "region": "West",
        "country": "United States",
        "state_name": "California",
        "city": "San Francisco",
        "product_id": "PROD-1001",
        "product_name": "Ergonomic Chair",
        "category": "Furniture",
        "sub_category": "Chairs",
        "quantity": "2",
        "unit_price": "250.00",
        "discount_pct": "0.10",
        "sales_amount": "450.00",
        "profit_amount": "110.00",
    }
    row.update(overrides)
    return row


def test_null_handling() -> None:
    """TC-01: Critical nulls are quarantined; non-critical nulls are safely imputed."""
    raw = pd.DataFrame(
        [
            _base_row(order_id=None),
            _base_row(order_id="ORD-2025-002", product_id=None),
            _base_row(order_id="ORD-2025-003", customer_id=None, discount_pct=None),
        ]
    )
    cleaned, quarantine, metrics = clean_sales_dataframe(raw)
    assert len(quarantine) == 2
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["customer_id"] == "UNKNOWN_CUST"
    assert cleaned.iloc[0]["discount_pct"] == 0.0
    assert metrics["row_accounting_balanced"] is True


def test_duplicate_removal() -> None:
    """TC-02: Exact duplicate lines are collapsed while multi-product orders remain distinct."""
    raw = pd.DataFrame(
        [
            _base_row(order_id="ORD-DUP-1", product_id="PROD-1001", sales_amount="450.00"),
            _base_row(order_id="ORD-DUP-1", product_id="PROD-1001", sales_amount="450.00"),
            _base_row(order_id="ORD-DUP-1", product_id="PROD-1002", sales_amount="300.00"),
        ]
    )
    cleaned, quarantine, metrics = clean_sales_dataframe(raw)
    assert len(quarantine) == 0
    assert metrics["duplicate_rows_removed"] == 1
    assert len(cleaned) == 2
    assert round(cleaned["sales_amount"].sum(), 2) == 750.00


def test_negative_amounts() -> None:
    """TC-03: Valid returns (neg qty & neg sales) are flagged; corrupt negatives are quarantined."""
    raw = pd.DataFrame(
        [
            _base_row(order_id="ORD-RET-1", quantity="-1", sales_amount="-200.00", profit_amount="-50.00"),
            _base_row(order_id="ORD-BAD-1", quantity="2", sales_amount="-200.00"),
            _base_row(order_id="ORD-BAD-2", unit_price="-10.00"),
            _base_row(order_id="ORD-OK-1", quantity="2", sales_amount="500.00"),
        ]
    )
    cleaned, quarantine, _ = clean_sales_dataframe(raw)
    assert len(quarantine) == 2
    assert len(cleaned) == 2
    ret_row = cleaned.loc[cleaned["order_id"] == "ORD-RET-1"].iloc[0]
    assert ret_row["is_return_flag"] == "Y"
    assert round(cleaned["sales_amount"].sum(), 2) == 300.00


def test_data_format_errors() -> None:
    """TC-04: Multi-format dates and currency strings parse cleanly; invalid dates quarantine."""
    raw = pd.DataFrame(
        [
            _base_row(order_id="ORD-FMT-1", order_date="03/14/2025", sales_amount="$1,250.50"),
            _base_row(order_id="ORD-FMT-2", order_date="14-Mar-2025", sales_amount=" $300.00 "),
            _base_row(order_id="ORD-FMT-BAD", order_date="NOT_A_DATE"),
        ]
    )
    cleaned, quarantine, _ = clean_sales_dataframe(raw)
    assert len(quarantine) == 1
    assert len(cleaned) == 2
    assert cleaned["order_date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-03-14", "2025-03-14"]
    assert round(cleaned["sales_amount"].sum(), 2) == 1550.50


def test_region_slicer_canonicalization() -> None:
    """TC-05: Region noise normalizes to 4 canonical slicer values; unknown regions quarantine."""
    raw = pd.DataFrame(
        [
            _base_row(order_id="ORD-R1", region=" east "),
            _base_row(order_id="ORD-R2", region="WEST"),
            _base_row(order_id="ORD-R3", region="central"),
            _base_row(order_id="ORD-R4", region="Sth"),
            _base_row(order_id="ORD-R5", region="MarsSector"),
        ]
    )
    cleaned, quarantine, _ = clean_sales_dataframe(raw)
    assert len(quarantine) == 1
    assert sorted(cleaned["region"].unique().tolist()) == ["Central", "East", "South", "West"]


def test_reconciliation_within_tolerance(tmp_path: Path) -> None:
    """TC-06: End-to-end star-schema build and SQL mirror reconcile within 0.1%."""
    raw_path = tmp_path / "raw.csv"
    processed_dir = tmp_path / "processed"
    quarantine_dir = tmp_path / "quarantine"

    raw_df = generate_dataset(num_rows=400, seed=7)
    raw_df.to_csv(raw_path, index=False)

    metrics = run_pipeline(raw_path, processed_dir, quarantine_dir)
    assert metrics["row_accounting_balanced"] is True

    report = reconcile(processed_dir)
    assert report["row_count_match"] is True
    assert report["sql_sales_variance_pct"] <= SALES_RECONCILIATION_TOLERANCE_PCT
    assert report["top10_products_match"] is True
    assert report["monthly_trend_match"] is True
