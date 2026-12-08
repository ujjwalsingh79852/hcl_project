"""Generate a realistic Kaggle-schema Retail & E-Commerce CSV with controlled anomalies.

Use this script to validate the end-to-end pipeline and all 5 key test cases
(nulls, duplicate rows, negative amounts, data format errors, and region slicer issues)
before or alongside loading a downloaded Kaggle Retail Sales CSV.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import random

import numpy as np
import pandas as pd

from config import DEFAULT_RAW_CSV


PRODUCTS = [
    ("PROD-1001", "Ergonomic Mesh Office Chair", "Furniture", "Chairs", 249.99, 0.28),
    ("PROD-1002", "Standing Desk Converter Pro", "Furniture", "Tables", 329.00, 0.24),
    ("PROD-1003", "UltraWide 34-inch Monitor", "Technology", "Monitors", 549.00, 0.22),
    ("PROD-1004", "Noise-Cancelling Wireless Headset", "Technology", "Accessories", 179.50, 0.32),
    ("PROD-1005", "Mechanical Tactile Keyboard", "Technology", "Accessories", 119.00, 0.35),
    ("PROD-1006", "Laser Multifunction Printer", "Technology", "Machines", 399.00, 0.19),
    ("PROD-1007", "Executive Leather Binder Set", "Office Supplies", "Binders", 42.00, 0.41),
    ("PROD-1008", "Recycled Copy Paper Case (5000)", "Office Supplies", "Paper", 54.00, 0.38),
    ("PROD-1009", "Smart Wi-Fi Mesh Router", "Technology", "Networking", 219.00, 0.25),
    ("PROD-1010", "Modular Bookcase 5-Tier", "Furniture", "Bookcases", 189.00, 0.21),
    ("PROD-1011", "4K USB-C Docking Station", "Technology", "Accessories", 149.00, 0.30),
    ("PROD-1012", "Thermal Label Printer", "Office Supplies", "Supplies", 129.00, 0.29),
    ("PROD-1013", "Acoustic Desk Partition Panel", "Furniture", "Furnishings", 89.00, 0.27),
    ("PROD-1014", "Archival Storage Boxes (12-Pack)", "Office Supplies", "Storage", 36.00, 0.40),
    ("PROD-1015", "Ergonomic Vertical Mouse", "Technology", "Accessories", 59.00, 0.36),
]

GEOGRAPHY = {
    "Central": [("United States", "Illinois", "Chicago"), ("United States", "Texas", "Dallas")],
    "East": [("United States", "New York", "New York"), ("United States", "Massachusetts", "Boston")],
    "South": [("United States", "Georgia", "Atlanta"), ("United States", "Florida", "Miami")],
    "West": [("United States", "California", "San Francisco"), ("United States", "Washington", "Seattle")],
}


def generate_dataset(num_rows: int = 2500, seed: int = 42) -> pd.DataFrame:
    """Create a synthetic Kaggle-compatible retail sales dataset with injected anomalies."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    start_date = datetime(2024, 1, 1)
    rows: list[dict] = []

    for idx in range(1, num_rows + 1):
        order_dt = start_date + timedelta(days=rng.randint(0, 729))
        ship_dt = order_dt + timedelta(days=rng.randint(1, 7))
        region = rng.choices(["West", "East", "Central", "South"], weights=[0.32, 0.28, 0.22, 0.18])[0]
        country, state_name, city = rng.choice(GEOGRAPHY[region])
        prod_id, prod_name, cat, sub_cat, unit_price, margin = rng.choice(PRODUCTS)
        qty = int(np_rng.integers(1, 8))
        discount = rng.choice([0.0, 0.0, 0.0, 0.05, 0.10, 0.15, 0.20])

        sales = round(qty * unit_price * (1.0 - discount), 2)
        profit = round(sales * (margin - discount * 0.6), 2)

        rows.append(
            {
                "order_id": f"ORD-{order_dt.year}-{100000 + idx}",
                "order_date": order_dt.strftime("%Y-%m-%d"),
                "ship_date": ship_dt.strftime("%Y-%m-%d"),
                "customer_id": f"CUST-{rng.randint(1001, 1450)}",
                "customer_segment": rng.choice(["Consumer", "Corporate", "Home Office"]),
                "channel": rng.choices(["E-Commerce", "Retail Store"], weights=[0.62, 0.38])[0],
                "region": region,
                "country": country,
                "state_name": state_name,
                "city": city,
                "product_id": prod_id,
                "product_name": prod_name,
                "category": cat,
                "sub_category": sub_cat,
                "quantity": qty,
                "unit_price": unit_price,
                "discount_pct": discount,
                "sales_amount": sales,
                "profit_amount": profit,
            }
        )

    df = pd.DataFrame(rows)

    # 1. Inject legitimate returns (negative quantity + negative sales/profit)
    for i in range(10, 25):
        df.loc[i, "quantity"] = -abs(int(df.loc[i, "quantity"]))
        df.loc[i, "sales_amount"] = -abs(float(df.loc[i, "sales_amount"]))
        df.loc[i, "profit_amount"] = -abs(float(df.loc[i, "profit_amount"]))

    # 2. Inject corrupt negative amounts (positive quantity but negative price/sales)
    for i in [30, 31, 32]:
        df.loc[i, "sales_amount"] = -199.99
        df.loc[i, "unit_price"] = -50.00

    # 3. Inject null anomalies (critical and non-critical)
    df.loc[40, "order_id"] = None
    df.loc[41, "product_id"] = None
    df.loc[42, "sales_amount"] = None
    df.loc[43, "customer_id"] = None
    df.loc[44, "discount_pct"] = None
    df.loc[45, "region"] = None

    # 4. Inject date and currency formatting anomalies
    df["sales_amount"] = df["sales_amount"].astype(object)
    df["order_date"] = df["order_date"].astype(object)
    df.loc[50, "order_date"] = "03/14/2025"
    df.loc[51, "order_date"] = "14-Mar-2025"
    df.loc[52, "order_date"] = "2025/04/02"
    df.loc[53, "order_date"] = "NOT_A_DATE"
    df.loc[54, "sales_amount"] = "$1,249.50"
    df.loc[55, "sales_amount"] = " $329.00 "

    # 5. Inject Region slicer casing/whitespace/abbreviation noise
    df.loc[60, "region"] = " east "
    df.loc[61, "region"] = "WEST"
    df.loc[62, "region"] = "central"
    df.loc[63, "region"] = "Sth"
    df.loc[64, "region"] = "UnknownZone"

    # 6. Inject exact duplicate rows
    duplicates = df.iloc[100:112].copy()
    df = pd.concat([df, duplicates], ignore_index=True)

    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sample Kaggle-format retail sales CSV.")
    parser.add_argument("--rows", type=int, default=2500, help="Base number of rows before duplicate injection.")
    parser.add_argument("--output", type=Path, default=DEFAULT_RAW_CSV, help="Output CSV path.")
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    df = generate_dataset(num_rows=args.rows)
    df.to_csv(args.output, index=False)
    print(f"Generated {len(df)} raw rows at {args.output}")


if __name__ == "__main__":
    main()
