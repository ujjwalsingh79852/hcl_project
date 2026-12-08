# Star-Schema & ER Data Model — Sales Performance Dashboard

## 1. Architectural Overview

The warehouse layer in **Oracle SQL** and the semantic model in **Power BI** follow a classic **Kimball Star Schema**:
- **Grain of `FACT_SALES`**: One reconciled order line item (`order_id` + `product_id` + `order_date` + `line_seq`).
- **Four Conformed Dimensions**: `DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`.
- **Two Operational Audit Tables** (Oracle SQL only): `STG_SALES_RAW` (landing table) and `ERR_SALES_QUARANTINE` (rejected/anomalous rows with explicit `error_reason`).

---

## 2. Star-Schema ER Diagram

```mermaid
erDiagram
    FACT_SALES {
        NUMBER sales_key PK
        VARCHAR2 order_id
        NUMBER date_key FK
        NUMBER product_key FK
        NUMBER customer_key FK
        NUMBER region_key FK
        VARCHAR2 channel
        NUMBER quantity
        NUMBER unit_price
        NUMBER discount_pct
        NUMBER sales_amount
        NUMBER profit_amount
        CHAR is_return_flag
        VARCHAR2 dq_status
        TIMESTAMP loaded_at
    }

    DIM_DATE {
        NUMBER date_key PK "YYYYMMDD"
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        VARCHAR2 quarter_name
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month "YYYY-MM"
        NUMBER day_of_week
        VARCHAR2 day_name
        CHAR is_weekend
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name
        VARCHAR2 category
        VARCHAR2 sub_category
        NUMBER standard_price
    }

    DIM_CUSTOMER {
        NUMBER customer_key PK
        VARCHAR2 customer_id UK
        VARCHAR2 customer_segment
        VARCHAR2 first_order_channel
    }

    DIM_REGION {
        NUMBER region_key PK
        VARCHAR2 region UK "Central, East, South, West"
        VARCHAR2 country
        VARCHAR2 state_name
        VARCHAR2 city
        VARCHAR2 region_manager
    }

    DIM_DATE ||--o{ FACT_SALES : "date_key (1:N)"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key (1:N)"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key (1:N)"
    DIM_REGION ||--o{ FACT_SALES : "region_key (1:N)"
```

---

## 3. Data Flow Architecture

```mermaid
flowchart LR
    A["Kaggle Retail Sales CSV\n(Raw Dirty Data)"] --> B["Python pandas Pipeline\nclean_sales_data.py"]
    B --> C["Quarantine CSV\n(Nulls, Corrupt Dates, Invalid Negatives)"]
    B --> D["Cleaned Star-Schema CSVs\n(dim_*.csv, fact_sales.csv)"]
    D --> E["Oracle SQL Staging\nSTG_SALES_RAW"]
    E --> F["Oracle ETL Merge\nDIM_* & FACT_SALES"]
    F --> G["Oracle BI Views\nVW_PBI_*"]
    G --> H["Power BI Semantic Model\n& Executive Dashboard"]
    B -.-> I["Reconciliation Engine\nreconcile.py (<= 0.1% delta)"]
    F -.-> I
    H -.-> I
```

---

## 4. Power BI Relationship & Cardinality Rules

| From (Many) | To (One) | Cardinality | Cross-Filter Direction | Active? |
|---|---|---|---|---|
| `FACT_SALES[date_key]` | `DIM_DATE[date_key]` | Many-to-One (`*:1`) | Single (`DIM_DATE -> FACT_SALES`) | Yes |
| `FACT_SALES[product_key]` | `DIM_PRODUCT[product_key]` | Many-to-One (`*:1`) | Single (`DIM_PRODUCT -> FACT_SALES`) | Yes |
| `FACT_SALES[customer_key]` | `DIM_CUSTOMER[customer_key]` | Many-to-One (`*:1`) | Single (`DIM_CUSTOMER -> FACT_SALES`) | Yes |
| `FACT_SALES[region_key]` | `DIM_REGION[region_key]` | Many-to-One (`*:1`) | Single (`DIM_REGION -> FACT_SALES`) | Yes |

> [!TIP]
> Marking `DIM_DATE` as the official **Date Table** (`DIM_DATE[full_date]`) in Power BI enables native Time Intelligence functions (`DATEADD`, `TOTALYTD`, `SAMEPERIODLASTYEAR`) used by `MoM Sales Growth %`.
