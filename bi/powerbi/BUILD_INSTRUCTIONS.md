# Power BI Reproducible Build Instructions

Native `.pbix` binary authoring requires Power BI Desktop (Windows GUI). In keeping with RONA's anti-fabrication rule, this package provides complete, verifiable source scripts rather than a stub `.pbix`.

## Steps to Assemble in Power BI Desktop
1. Export any dataset slice from DuckDB using the RONA CLI or DuckDB CLI:
   ```sql
   COPY (SELECT * FROM fact_orders WHERE dataset_id = 'olist_brazil') TO 'D:\laragon\www\rona\bi\powerbi\exports\fact_orders.csv' (HEADER, DELIMITER ',');
   COPY (SELECT * FROM fact_order_items WHERE dataset_id = 'olist_brazil') TO 'D:\laragon\www\rona\bi\powerbi\exports\fact_order_items.csv' (HEADER, DELIMITER ',');
   COPY (SELECT * FROM fact_shipments WHERE dataset_id = 'olist_brazil') TO 'D:\laragon\www\rona\bi\powerbi\exports\fact_shipments.csv' (HEADER, DELIMITER ',');
   COPY (SELECT * FROM dim_customer WHERE dataset_id = 'olist_brazil') TO 'D:\laragon\www\rona\bi\powerbi\exports\dim_customer.csv' (HEADER, DELIMITER ',');
   COPY (SELECT * FROM dim_product WHERE dataset_id = 'olist_brazil') TO 'D:\laragon\www\rona\bi\powerbi\exports\dim_product.csv' (HEADER, DELIMITER ',');
   ```
2. Open Power BI Desktop -> **Get Data** -> **Blank Query** -> **Advanced Editor** and paste `power_query_star_schema.pq`.
3. Configure relationships per `model_schema.json` (single-direction filtering from `dim_*` to `fact_*`, never `fact_order_items` directly to `fact_shipments` to avoid fan-out).
4. Create a `_Measures` table and paste all DAX formulas from `dax_measures.dax`.
5. Apply RONA's Playful Editorial Commerce color theme (`#FFF9F1`, `#F47748`, `#E85C91`, `#382A32`, `#B8EBD1`, `#FFE39A`).
