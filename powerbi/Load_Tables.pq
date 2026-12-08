// Power Query (M) for Power BI Desktop: Home > Transform data > New Source > Blank Query > Advanced Editor.
// 1) Create a text parameter "DataFolder" (Manage Parameters > New), e.g.  C:\projects\olist\data\clean\   (keep the trailing backslash)
// 2) Create one blank query per table below, paste the matching block, and name the query exactly as the table name.
// Zip prefixes stay TEXT so leading zeros are preserved.

// ---- fact_orders ----
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_orders.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"order_id", type text}, {"customer_id", type text}, {"customer_unique_id", type text}, {"order_status", type text},
        {"purchase_ts", type datetime}, {"approved_ts", type datetime}, {"carrier_ts", type datetime}, {"delivered_ts", type datetime}, {"estimated_ts", type datetime},
        {"purchase_date_key", Int64.Type}, {"has_items", Int64.Type}, {"is_revenue_order", Int64.Type},
        {"items_value", type number}, {"freight_value", type number}, {"payment_total", type number}, {"n_payments", Int64.Type},
        {"date_logic_issue", Int64.Type}, {"delivery_valid", Int64.Type}, {"delivery_days", type number}, {"is_late", Int64.Type},
        {"days_late", Int64.Type}, {"delivery_bucket", type text}, {"review_score", Int64.Type}, {"n_reviews", Int64.Type}}, "en-US")
in
    Typed

// ---- fact_order_items ----
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_order_items.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"order_item_id", Int64.Type}, {"product_id", type text}, {"seller_id", type text},
        {"shipping_limit_ts", type datetime}, {"price", type number}, {"freight_value", type number}}, "en-US")
in
    Typed

// ---- fact_payments ----
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_payments.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"payment_sequential", Int64.Type}, {"payment_type", type text},
        {"payment_installments", Int64.Type}, {"payment_value", type number}}, "en-US")
in
    Typed

// ---- fact_reviews (free-text comments dropped: they are large and not used by the dashboard) ----
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_reviews.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Slim = Table.RemoveColumns(Promoted, {"comment_title", "comment_message"}),
    Typed = Table.TransformColumnTypes(Slim, {{"review_id", type text}, {"order_id", type text}, {"review_score", Int64.Type}, {"has_comment", Int64.Type},
        {"creation_date", type date}, {"answer_ts", type datetime}}, "en-US")
in
    Typed

// ---- dim_customer ----
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_customer.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"customer_unique_id", type text}, {"customer_city", type text}, {"customer_state", type text}, {"customer_zip_prefix", type text}}, "en-US")
in
    Typed

// ---- dim_product ----
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_product.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"product_id", type text}, {"category_pt", type text}, {"category_en", type text},
        {"name_length", Int64.Type}, {"description_length", Int64.Type}, {"photos_qty", Int64.Type}, {"weight_g", Int64.Type}, {"length_cm", Int64.Type},
        {"height_cm", Int64.Type}, {"width_cm", Int64.Type}, {"category_missing", Int64.Type}, {"translation_missing", Int64.Type}}, "en-US")
in
    Typed

// ---- dim_seller ----
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_seller.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"seller_id", type text}, {"seller_zip_prefix", type text}, {"seller_city_raw", type text},
        {"seller_city", type text}, {"seller_state", type text}, {"city_was_cleaned", Int64.Type}}, "en-US")
in
    Typed

// ---- dim_date ----
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"date_key", Int64.Type}, {"full_date", type date}, {"year", Int64.Type}, {"quarter", Int64.Type}, {"month", Int64.Type},
        {"month_name", type text}, {"year_month", type text}, {"day_of_week", Int64.Type}, {"day_name", type text}, {"in_trend_window", Int64.Type}}, "en-US")
in
    Typed
