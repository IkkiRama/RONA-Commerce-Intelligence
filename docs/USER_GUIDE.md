# RONA User, Analyst & Administrator Guide (`docs/USER_GUIDE.md`)

## 1. Guest Analyst Walkthrough
1. **Editorial Landing Page (`/`)**: Inspect the live DuckDB warehouse pulse, preview RFM customer archetypes, and open the Workspace in Guest Mode with zero mandatory registration.
2. **Dataset Switcher (Topbar)**: Toggle seamlessly between empirical (`UCI Online Retail II`, `Olist Brazilian E-Commerce`) and synthetic (`RONA Synthetic Commerce Studio`) sources. Every view displays an explicit provenance badge (`EMPIRICAL` / `SYNTHETIC` / `SIMULATED` / `EXPERIMENTAL` / `UNAVAILABLE`) and historical date bounds.
3. **Keyboard Navigation (`Ctrl+K`)**: Jump directly to any of the 34 analytical modules across Workspace, Customers, Recommendations, Marketing & Growth, Operations, Data & Models, and System.
4. **Accessible Exports**: Every ECharts visualization includes a **Table View** toggle, CSV download, and PNG export; the SQL Workspace and Reports Center support CSV, JSON, Markdown, Print/PDF, and LaTeX tables.

## 2. Administrator & MLOps Guide
1. Unlock protected operations in **System → Settings** using `RONA_ADMIN_TOKEN` (see `.env.example`).
2. **System → Data Sync**: Trigger the 11-step synchronization pipeline with automatic DuckDB `.bak` snapshot and rollback protection.
3. **Data & Models → Model Lab & Registry**: Inspect PSI/KS distribution drift and promote validated candidate models to Champion.
4. **Data & Models → Synthetic Commerce Studio**: Regenerate seeded relational commerce datasets to benchmark margin-aware CLV, event funnels, CUPED A/B tests, and inventory policies.

## 3. 3-Minute Portfolio Demo Script
- **0:00–0:35 (Brand & Provenance)**: Open `/` -> show Playful Editorial Commerce design, `ID`/`EN` bilingual switch, and live DuckDB pulse.
- **0:35–1:15 (BI & Customer Intelligence)**: Enter `/workspace` on `UCI Online Retail II` (`52,211` orders, GBP, `GMV != Platform Revenue` disclosure) -> open `Segmentation` (K-Means PCA scatter + centroid-ranked labels) -> open `Churn` (strict `[T_min, T_cutoff]` cutoff + SHAP + calibration).
- **1:15–2:00 (RecSys & Experimentation)**: Open `Recommendation Lab` (6-model temporal holdout) -> `Market Basket` (FP-Growth network) -> `A/B Testing` (SRM + CUPED + O'Brien-Fleming) -> `Uplift Modeling` (S/T/X/AIPW Qini curves on `synthetic_commerce`).
- **2:00–3:00 (Retail Ops, Geography, NLP & SQL)**: Switch to `Olist Brazilian E-Commerce` -> inspect `Delivery` corridors, `Geography` MapLibre map, `Reviews NLP` (Portuguese TF-IDF + NMF topics), and execute a live query in `SQL Workspace`.
