# RONA User, Analyst & Administrator Guide (`docs/USER_GUIDE.md`)

## 1. Guest Analyst Walkthrough
1. **Editorial Landing Page (`/`)**: Inspect the live DuckDB warehouse pulse (`155,149` orders across UCI, Olist, Criteo Uplift, and Synthetic Commerce Studio), toggle `EN`/`ID`, preview RFM customer archetypes, and open the Workspace in Guest Mode with zero mandatory registration.
2. **Dataset Switcher (Topbar)**: Toggle seamlessly between empirical (`UCI Online Retail II`, `Olist Brazilian E-Commerce`), experimental (`Criteo Uplift Prediction Sample`), and synthetic (`RONA Synthetic Commerce Studio`) sources. Every view displays an explicit provenance badge (`EMPIRICAL` / `SYNTHETIC` / `SIMULATED` / `EXPERIMENTAL` / `UNAVAILABLE`) and historical date bounds, plus shareable `?dataset=` URLs.
3. **Keyboard Navigation (`Ctrl+K`)**: Jump directly to any of the **38** analytical routes across Workspace, Customers, Recommendations, Marketing & Growth, Operations, Data & Models, and System.
4. **Data Explorer & Template Ingestion (`/workspace/data/explorer`)**: View dataset capability tags (`Events`, `Uplift`, `Reviews`, `Delivery`, `Inventory`, `Margins`) or download the 1-click Sample CSV Template (`rona_sample_orders_template.csv`) to test authorized file ingestion.
5. **Accessible Exports**: Every ECharts visualization includes a **Table View** toggle, CSV, PNG, and vector SVG export; the SQL Workspace and Reports Center support Multi-sheet XLSX, CSV, JSON, Markdown, Print/PDF, and LaTeX tables.

## 2. Administrator & MLOps Guide
1. Unlock protected operations in **System -> Settings** using `RONA_ADMIN_TOKEN` (see `.env.example`).
2. **System -> Data Sync**: Trigger the 11-step synchronization pipeline, create or restore `.duckdb.bak` warehouse snapshots, adjust persistent sync schedules (`6h`–`48h`), and audit verified HMAC-SHA256 commerce webhook deliveries (`X-RONA-Signature`).
3. **Data & Models -> Model Lab**: Train bounded Churn/Inactivity or CLV candidate models, inspect PSI/KS distribution drift, compare candidate vs Champion metrics, and promote validated candidates.
4. **Data & Models -> Synthetic Commerce Studio**: Regenerate seeded relational commerce datasets to benchmark margin-aware CLV, event funnels, CUPED A/B tests, and inventory policies.

## 3. 3-Minute Portfolio Demo Script
- **0:00–0:35 (Brand & Provenance)**: Open `/` -> highlight Playful Editorial Commerce design, `ID`/`EN` bilingual switch, and live DuckDB pulse.
- **0:35–1:15 (BI & Customer Intelligence)**: Enter `/workspace` on `UCI Online Retail II` (`41,403` valid orders, GBP, `GMV != Platform Revenue` disclosure) -> open `Segmentation` (K-Means PCA scatter + centroid-ranked labels) -> open `Churn` (strict `[T_min, T_cutoff]` cutoff + SHAP + calibration).
- **1:15–2:00 (RecSys & Experimentation)**: Open `Recommendation Lab` (6-model temporal holdout) -> `Market Basket` (FP-Growth network) -> `A/B Testing` (SRM + CUPED + O'Brien-Fleming) -> `Uplift Modeling` (`criteo_uplift` 50,000 subjects & `synthetic_commerce`).
- **2:00–3:00 (Retail Ops, Geography, NLP & SQL)**: Switch to `Olist Brazilian E-Commerce` -> inspect `Delivery` corridors, `Geography` MapLibre map, `Reviews NLP` (Portuguese TF-IDF + NMF topics), Model Lab candidate trainer, and execute a live read-only query in `SQL Workspace`.
