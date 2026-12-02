# Power BI Reproducible Build Instructions

Native `.pbix` binary authoring requires Power BI Desktop (Windows GUI). In keeping with RONA's anti-fabrication rule, this package provides complete, verifiable source scripts rather than a stub `.pbix`.

## Steps to Assemble in Power BI Desktop
1. Run the one-command star-schema exporter for any verified dataset in DuckDB:
   ```powershell
   D:\laragon\www\rona\backend\.venv\Scripts\python.exe D:\laragon\www\rona\bi\powerbi\export_powerbi_tables.py --dataset olist_brazil
   ```
   *(Or manually export `fact_orders`, `fact_order_items`, `fact_shipments`, `dim_customer`, and `dim_product` filtered to a single `dataset_id` via DuckDB `COPY ... TO ... (HEADER, DELIMITER ',')`.)*
2. Open Power BI Desktop -> **Get Data** -> **Blank Query** -> **Advanced Editor** and paste `power_query_star_schema.pq` (pointing to `bi/powerbi/exports/<dataset>/`).
3. Configure relationships per `model_schema.json` (single-direction filtering from `dim_*` to `fact_*`, never `fact_order_items` directly to `fact_shipments` to avoid fan-out).
4. Create a `_Measures` table and paste all DAX formulas from `dax_measures.dax`.
5. Apply RONA's Playful Editorial Commerce theme via **View** -> **Themes** -> **Browse for themes** -> select `bi/powerbi/rona_theme.json` (`#FFF9F1`, `#F47748`, `#E85C91`, `#382A32`, `#2A6F97`, `#2B8A63`).
