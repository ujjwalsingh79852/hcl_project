// =============================================================================
// Power Query M Scripts — Sales Performance Dashboard
// Option A: Load from local cleaned star-schema CSVs (data/processed/)
// Option B: Load directly from Oracle Database views/tables
// =============================================================================

// -----------------------------------------------------------------------------
// Parameter: pDataFolder (Update to your local repo data/processed path)
// -----------------------------------------------------------------------------
"C:\Users\ujjwalvictus\.gemini\antigravity\scratch\sales-performance-dashboard\data\processed"
meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// -----------------------------------------------------------------------------
// Query: FACT_SALES (CSV Mode)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_sales.csv"), [Delimiter=",", Columns=14, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_key", Int64.Type},
        {"order_id", type text},
        {"date_key", Int64.Type},
        {"product_key", Int64.Type},
        {"customer_key", Int64.Type},
        {"region_key", Int64.Type},
        {"channel", type text},
        {"quantity", Int64.Type},
        {"unit_price", Currency.Type},
        {"discount_pct", Percentage.Type},
        {"sales_amount", Currency.Type},
        {"profit_amount", Currency.Type},
        {"is_return_flag", type text},
        {"dq_status", type text}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: DIM_DATE (CSV Mode)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_date.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year_num", Int64.Type},
        {"quarter_num", Int64.Type},
        {"quarter_name", type text},
        {"month_num", Int64.Type},
        {"month_name", type text},
        {"year_month", type text},
        {"day_of_week", Int64.Type},
        {"day_name", type text},
        {"is_weekend", type text}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: DIM_PRODUCT (CSV Mode)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_product.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"product_key", Int64.Type},
        {"product_id", type text},
        {"product_name", type text},
        {"category", type text},
        {"sub_category", type text},
        {"standard_price", Currency.Type}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: DIM_CUSTOMER (CSV Mode)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_customer.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"customer_key", Int64.Type},
        {"customer_id", type text},
        {"customer_segment", type text},
        {"first_order_channel", type text}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: DIM_REGION (CSV Mode)
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_region.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"region_key", Int64.Type},
        {"region", type text},
        {"country", type text},
        {"state_name", type text},
        {"city", type text},
        {"region_manager", type text}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: FACT_SALES (Oracle Mode Example - swap server/service name)
// -----------------------------------------------------------------------------
// let
//     Source = Oracle.Database("localhost:1521/ORCLPDB1", [HierarchicalNavigation=true]),
//     Schema = Source{[Schema="RETAIL_DW"]}[Data],
//     FactSales = Schema{[Name="FACT_SALES"]}[Data]
// in
//     FactSales
