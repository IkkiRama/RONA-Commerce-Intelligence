# RONA — Customer & Commerce Intelligence Platform

> *"Every Customer Has a Story."* — **Understand people. Build better experiences.**

RONA is an open-source, end-to-end **Customer & Commerce Intelligence Platform** built as a modular monolith (`FastAPI` + `DuckDB` + `Next.js` + `TypeScript` + `Apache ECharts` + `MapLibre GL`). It integrates Business Intelligence, Customer 360°, Segmentation, Temporal Churn/Inactivity Prediction, BG/NBD + GBDT CLV, Recommendation Systems, Market Basket Analysis, A/B Experimentation (SRM, CUPED, Sequential O'Brien-Fleming, Bayesian), Causal Uplift Modeling, Demand Forecasting, Delivery Risk, Geographic Maps, Multilingual Review NLP, and MLOps Governance.

---

## Verified Empirical Highlights (Executed Directly on DuckDB Warehouse)

> Every figure below comes from executed pipelines (`notebooks/run_portfolio_benchmarks.py`) against verified datasets in `data/warehouse/rona.duckdb` — never fabricated and never mixing empirical with synthetic data.

| Dataset | Provenance | Coverage | Valid Orders | GMV | Key Empirical Findings |
| :--- | :--- | :--- | ---: | ---: | :--- |
| **UCI Online Retail II** | `EMPIRICAL` (CC BY 4.0) | `2009-12-01` → `2011-12-09` | 41,403 | £20,125,839.17 | Repeat rate **72.3%** (`5,856` buyers); K-Means Silhouette **0.3656** (ARI **0.9611**); 90d Churn LightGBM ROC-AUC **0.8137** / PR-AUC **0.8295**; GBDT CLV MAE **£871.71**; SVD RecSys NDCG@8 **0.0793**; LightGBM 28d Forecast MASE **0.932**. |
| **Olist Brazilian E-Commerce** | `EMPIRICAL` (CC BY-NC-SA 4.0) | `2016-09-04` → `2018-10-17` | 98,207 | R$15,740,216.93 | Repeat rate **3.04%** (`94,990` deduplicated `customer_unique_id` buyers); K-Means Silhouette **0.3832**; Checkout-time Late Delivery ROC-AUC **0.6426** (`8.06%` late); Portuguese Review TF-IDF Macro-F1 **0.6477**. |
| **Criteo Uplift Prediction Sample** | `EXPERIMENTAL` (Criteo Research) | `2018-01-01` (50,000 subjects) | — | — | Randomized ad-exposure sample (`43,823` treatment / `6,177` control); overall `visit` ATE **+0.01429** vs Top-20% S-Learner targeted ATE **+0.0495** (**AUUC 181.62**). |
| **RONA Synthetic Commerce Studio** | `SYNTHETIC` (`seed=42`) | `2025-10-31` → `2026-10-31` | 3,372+ | IDR | Full 14-table relational commerce simulation (`1,200` buyers, `11,190` sessions, `41,353` events, `3,000` randomized A/B subjects): CUPED variance reduction **9.53%**, S-Learner Uplift AUUC **47.31**. |

---

## Platform Visual Showcase

| Editorial Landing (`EN` / `ID` + Light Theme) | Executive BI Overview (`UCI Online Retail II`) |
| :---: | :---: |
| ![RONA Editorial Landing Page](docs/screenshots/landing_editorial_light.png) | ![RONA Executive Overview](docs/screenshots/executive_overview_uci.png) |
| **Customer RFM Segmentation (`K-Means`)** | **Olist Brazil Logistics Map (`MapLibre GL`)** |
| ![Customer Segmentation](docs/screenshots/customer_segmentation_rfm.png) | ![Olist Geography Map](docs/screenshots/olist_geography_map.png) |
| **Criteo Causal Uplift (`50,000` Subjects Qini)** | **Read-Only DuckDB SQL Workspace (Dark Mode)** |
| ![Criteo Uplift Qini Curve](docs/screenshots/criteo_uplift_qini.png) | ![SQL Workspace Dark](docs/screenshots/sql_workspace_dark.png) |

---

## Architecture & Scientific Integrity

- **Zero Data Leakage**: Churn and CLV features compute strictly on `[T_min, T_cutoff]` and evaluate on `(T_cutoff, T_cutoff + H]`. Recommendation evaluation holds out each repeat buyer's latest order.
- **No Fan-Out Double Counting**: `fact_orders`, `fact_order_items`, `fact_payments`, `fact_shipments`, and `fact_reviews` maintain separate grains and are pre-aggregated prior to joins.
- **GMV ≠ Platform Revenue**: Platform revenue, COGS, and contribution margins are displayed only when empirically present; otherwise visibly labeled `Unavailable in Source`.
- **Mandatory `ProvenanceEnvelope`**: Every API response and UI route displays provenance (`EMPIRICAL` / `SYNTHETIC` / `SIMULATED` / `EXPERIMENTAL` / `UNAVAILABLE`), date coverage, analytical grain, and sample size.
- **Read-Only SQL Sandbox**: SQL Workspace opens DuckDB with `read_only=True`, rejects DDL/DML/PRAGMA/COPY/ATTACH, and blocks file-reading table functions (`read_csv`, `read_parquet`, `glob`).

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + DuckDB)
```powershell
D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir D:\laragon\www\rona\backend --host 127.0.0.1 --port 8000
```

### 2. Frontend (Next.js App Router)
```powershell
$env:Path = 'D:\laragon\bin\nodejs\node-v24.12.0-win-x64\node-v24.12.0-win-x64;' + $env:Path
Set-Location D:\laragon\www\rona\frontend
npm.cmd run dev
```

### 3. Tests, Notebooks & Reproducible Benchmarks
```powershell
# Backend Pytest (Warehouse, ML, Webhooks, Backups & Model Lab)
$env:PYTHONPATH='D:\laragon\www\rona\backend'
D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m pytest D:\laragon\www\rona\backend\tests -v

# Headless Chromium Playwright E2E (with live :8000 and :3000 servers)
$env:RONA_RUN_E2E='1'; $env:PYTHONPATH='D:\laragon\www\rona\backend'
D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m pytest D:\laragon\www\rona\backend\tests\test_e2e_playwright.py -v

# Reproducible Jupyter Notebooks & Empirical Benchmarks
D:\laragon\www\rona\backend\.venv\Scripts\python.exe D:\laragon\www\rona\notebooks\build_notebooks.py
D:\laragon\www\rona\backend\.venv\Scripts\python.exe D:\laragon\www\rona\notebooks\run_portfolio_benchmarks.py

# Frontend Typecheck, Vitest & Build
npx.cmd tsc --noEmit && npm.cmd run test -- --run && npm.cmd run build
```

---

## Portfolio Documentation & Governance
- [Architecture](docs/ARCHITECTURE.md) · [Design System](docs/DESIGN_SYSTEM.md) · [Data Dictionary](docs/DATA_DICTIONARY.md)
- [Data Sources](docs/DATA_SOURCES.md) · [Experimentation & Causal Methodology](docs/EXPERIMENTATION.md) · [Model Registry](docs/MODEL_REGISTRY.md)
- [Case Studies](docs/case_studies/) · [Power BI Package & Exporter](bi/powerbi/BUILD_INSTRUCTIONS.md) · [Power BI Theme JSON](bi/powerbi/rona_theme.json) · [User & Demo Guide](docs/USER_GUIDE.md)
- [MIT License](LICENSE) · [Security Policy](SECURITY.md) · [Contributing Guide](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
