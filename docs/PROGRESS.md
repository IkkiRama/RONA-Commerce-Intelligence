# RONA Project Progress (`docs/PROGRESS.md`)

**Last Updated**: 2026-11-28
**Project Root**: `D:\laragon\www\rona`
**Current Phase**: v1.0.0 Production Complete & Verified

## Completed Modules
- **Phase 0 & 1 (Foundation & Data Warehouse)**: DuckDB star schema (`dim_*` & grain-separated `fact_*`, `151.26 MB`, `155,149` orders, `1,180,196` items, `103,176` pseudonymous buyers), read-only SQL guard, Pandera/SQL integrity suite, 11-step sync engine with `.bak` rollback, `uci_retail_ii`, `olist_brazil`, `criteo_uplift` (`50,000` Parquet sample), `synthetic_commerce`, and CSV/XLSX upload.
- **Phase 2 & 3 (BI & Customer Intelligence)**: Editorial landing page, 7-group WorkspaceShell (38 workspace routes, `ID`/`EN`, Light/Dark/System, `Ctrl+K`, Share `?dataset=`, Alerts bell), Overview, Sales Intelligence, Product ABC×XYZ Matrix, Custom Dashboard, Favorites, Customer 360°, Segmentation, Cohorts (`Immature` guard), Customer Journey.
- **Phase 4 & 5 (Predictive ML & RecSys)**: Point-in-time Feature Store, Calibrated Churn/Inactivity (LightGBM/XGBoost/RF/Logistic + Survival + SHAP), Exact `hyp2f1` BG/NBD + Gamma-Gamma MLE + GBDT CLV, 6-model Recommendation Lab, FP-Growth Market Basket Network, Product Affinity, Next Purchase Prediction.
- **Phase 6 & 7 (Experimentation & Causal Uplift)**: Campaign Analytics, Responsible Audience Builder, A/B Testing Lab (MDE planner, SRM $\chi^2$, CUPED, O'Brien-Fleming sequential, Bayesian), Uplift Modeling (S/T/X/AIPW Qini/AUUC on `criteo_uplift` & `synthetic_commerce`), SLSQP Promotion Optimizer, 1,000-draw Strategy Simulator.
- **Phase 8–11 (Operations, NLP, MLOps & Deliverables)**: Demand Forecasting (Naive, SNaive, ETS, LightGBM, Croston-SBA), Inventory, Checkout-Time Delivery Risk, Empirical-Bayes Sellers, MapLibre Geography, Payments, Pricing & Margin Break-Even, Consensus Anomalies, Multilingual Review NLP, SQL Workspace, Schema Explorer, Model Lab & Performance/OOD Monitor, Synthetic Studio, Reports & Multi-Sheet XLSX/CSV/JSON/PNG/SVG/LaTeX exports, System Status & Changelog, Power BI build package, 5 Empirical Case Studies (`docs/case_studies/`), Docker & CI.

## Verification Status
- Backend pytest: verified across warehouse isolation, security, predictive ML, webhooks/backups/scheduler, and candidate model training (`test_warehouse.py`, `test_analytics_ml.py`, `test_automation_webhooks.py`).
- Automated Playwright E2E regression (`backend/tests/test_e2e_playwright.py`): verifies landing `EN`/`ID` switch, workspace dark mode toggle, read-only SQL query execution, Sync Center governance panels, and Model Lab candidate training UI with zero console or 5xx API errors.
- Reproducible notebooks (`notebooks/*.ipynb`) and empirical benchmark script (`notebooks/run_portfolio_benchmarks.py`): completed cleanly (`benchmark_summary.json` + 5 case studies including `criteo_uplift`).
- Frontend verification (`tsc --noEmit` 0 errors, `vitest --run`, `next build` 48/48 static pages): passed cleanly.
