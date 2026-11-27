# RONA Project Progress (`docs/PROGRESS.md`)

**Last Updated**: 2026-11-27
**Project Root**: `D:\laragon\www\rona`
**Current Phase**: Phases 0–10 Complete & Verified

## Completed Modules
- **Phase 0 & 1 (Foundation & Data Warehouse)**: DuckDB star schema (`dim_*` & grain-separated `fact_*`), read-only SQL guard, Pandera/SQL integrity suite, 11-step sync engine with `.bak` rollback, `uci_retail_ii` (`52,211` orders / `1,061,859` items), `olist_brazil` (`99,441` orders / `96,096` deduplicated buyers / `98,410` PT reviews), `synthetic_commerce` (`3,497` orders / `41,353` events / `3,000` experiments), CSV/XLSX upload.
- **Phase 2 & 3 (BI & Customer Intelligence)**: Editorial landing page, 7-group WorkspaceShell (`ID`/`EN`, Light/Dark/System, `Ctrl+K`), Overview, Sales Intelligence, Product ABC×XYZ Matrix, Custom Dashboard, Favorites, Customer 360°, Segmentation (RFM/K-Means/GMM/Hierarchical/DBSCAN + PCA), Cohorts (`Immature` guard), Customer Journey.
- **Phase 4 & 5 (Predictive ML & RecSys)**: Point-in-time Feature Store, Calibrated Churn/Inactivity (LightGBM/XGBoost/RF/Logistic + Survival + SHAP), BG/NBD + Gamma-Gamma + GBDT CLV, 6-model Recommendation Lab (temporal last-order holdout), FP-Growth Market Basket Network, Next Purchase Prediction.
- **Phase 6 & 7 (Experimentation & Causal Uplift)**: Campaign Analytics, Responsible Audience Builder, A/B Testing Lab (MDE planner, SRM $\chi^2$, CUPED, O'Brien-Fleming sequential, Bayesian), Uplift Modeling (S/T/X/AIPW Qini/AUUC), SLSQP Promotion Optimizer, 1,000-draw Strategy Simulator.
- **Phase 8, 9 & 10 (Operations, NLP, MLOps & Deliverables)**: Demand Forecasting (Naive, SNaive, ETS, LightGBM, Croston-SBA), Inventory, Checkout-Time Delivery Risk, Empirical-Bayes Sellers, MapLibre Geography, Payments & Pricing, Consensus Anomalies, Multilingual Review NLP, SQL Workspace, Schema Explorer, Model Registry & PSI/KS Drift, Synthetic Studio, Reports, Power BI build package, 5 Empirical Case Studies (`docs/case_studies/`), Docker & CI.

## Verification Status
- Backend pytest: `10 passed` (`test_warehouse.py` + `test_analytics_ml.py`).
- Empirical benchmark script (`notebooks/run_portfolio_benchmarks.py`): completed cleanly (`benchmark_summary.json` + 5 case studies).
- Frontend verification (`tsc --noEmit`, `vitest --run` 4/4, `next build` 44/44 pages) & live browser audit: passed cleanly with zero console or HTTP >=400 errors.
