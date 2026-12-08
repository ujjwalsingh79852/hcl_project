"""Configuration and canonical schema contracts for the Sales Performance Dashboard ETL."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
QUARANTINE_DATA_DIR = DATA_DIR / "quarantine"
DOCS_DIR = PROJECT_ROOT / "docs"

DEFAULT_RAW_CSV = RAW_DATA_DIR / "kaggle_retail_sales.csv"

# Measurable acceptance criteria: 0.1% reconciliation tolerance
SALES_RECONCILIATION_TOLERANCE_PCT = 0.10

# Canonical regions for Power BI Region Slicer
CANONICAL_REGIONS = {
    "central": "Central",
    "cent": "Central",
    "c": "Central",
    "east": "East",
    "e": "East",
    "south": "South",
    "sth": "South",
    "s": "South",
    "west": "West",
    "w": "West",
}

REGION_MANAGERS = {
    "Central": "A. Sharma",
    "East": "M. Chen",
    "South": "R. Patel",
    "West": "L. Alvarez",
}

CANONICAL_SEGMENTS = {
    "consumer": "Consumer",
    "corporate": "Corporate",
    "home office": "Home Office",
    "home_office": "Home Office",
}

CANONICAL_CHANNELS = {
    "e-commerce": "E-Commerce",
    "ecommerce": "E-Commerce",
    "online": "E-Commerce",
    "web": "E-Commerce",
    "retail": "Retail Store",
    "retail store": "Retail Store",
    "in-store": "Retail Store",
    "store": "Retail Store",
}

EXPECTED_RAW_COLUMNS = [
    "order_id",
    "order_date",
    "ship_date",
    "customer_id",
    "customer_segment",
    "channel",
    "region",
    "country",
    "state_name",
    "city",
    "product_id",
    "product_name",
    "category",
    "sub_category",
    "quantity",
    "unit_price",
    "discount_pct",
    "sales_amount",
    "profit_amount",
]

DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%d-%b-%Y",
    "%b %d, %Y",
    "%m-%d-%Y",
)
