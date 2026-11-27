// RONA Power Query (M) — Star Schema Loader from Parquet/CSV Exports
// Export DuckDB tables via:
//   COPY (SELECT * FROM fact_orders WHERE dataset_id='olist_brazil') TO 'fact_orders.csv' (HEADER, DELIMITER ',');
let
    BaseFolder = "D:\laragon\www\rona\bi\powerbi\exports\",
    LoadCsv = (fileName as text) =>
        let
            Source = Csv.Document(File.Contents(BaseFolder & fileName), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
        in
            Promoted,

    FactOrders = Table.TransformColumnTypes(LoadCsv("fact_orders.csv"), {
        {"ordered_at", type datetime},
        {"delivered_at", type datetime},
        {"items_gross_amount", type number},
        {"freight_amount", type number},
        {"net_merchandise_value", type number},
        {"is_cancelled", type logical}
    }),
    DimCustomer = LoadCsv("dim_customer.csv"),
    DimProduct = LoadCsv("dim_product.csv")
in
    FactOrders
