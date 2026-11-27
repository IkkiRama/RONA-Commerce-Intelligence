# RONA Roadmap (`docs/ROADMAP.md`)

> *Every Customer Has a Story* — Complete Phase 0–10 implementation checklist mapped to all 28 specification sections.

## Phase 0 — Foundation
- [x] Modular monolith repository structure (`backend/`, `frontend/`, `data/`, `docs/`, `bi/powerbi/`, `notebooks/`)
- [x] `AGENTS.md`, `docs/PROGRESS.md`, `docs/ROADMAP.md`, `.env.example`, `.gitignore`
- [x] Design system (`docs/DESIGN_SYSTEM.md`), architecture (`docs/ARCHITECTURE.md`), and data governance docs
- [x] Original RONA SVG brand assets (wordmark, mark, favicon, social preview, monochrome)
- [x] Distinctive Playful Editorial Commerce landing page (asymmetric hero, interactive preview, dataset transparency ledger, guest access)
- [x] Next.js App Router workspace shell (7-group sidebar, dataset switcher, `Ctrl+K` command palette, `ID`/`EN` i18n, Light/Dark/System themes, Compact/Comfortable density)

## Phase 1 — Data Foundation
- [x] Star-schema DuckDB analytical warehouse (`dim_dataset`, `dim_customer`, `dim_product`, `dim_seller`, `dim_location`, `dim_date`, `dim_channel`, `fact_orders`, `fact_order_items`, `fact_payments`, `fact_shipments`, `fact_reviews`, `fact_sessions`, `fact_events`, `fact_campaigns`, `fact_experiments`, `fact_inventory`)
- [x] Empirical connectors: UCI Online Retail II (`uci_retail_ii`), Olist Brazilian E-Commerce (`olist_brazil`), plus graceful `unavailable` state for unconfigured GA4/Criteo endpoints
- [x] Authorized CSV/XLSX upload connector with size/type limits and temporary cleanup
- [x] Reproducible Synthetic Commerce Studio (`synthetic_commerce`)
- [x] Pandera & SQL relational integrity / reconciliation validation
- [x] 11-step One-Click Update All Data sync orchestrator with mutex lock, checkpointing, backup & rollback
- [x] Read-only SQL workspace guard (`read_only=True`, single-statement `SELECT`/`WITH`, file-reader function blocklist)
- [x] Phase 1 pytest suite (grain reconciliation, dataset isolation, sync rollback, SQL injection guard)

## Phase 2 — Business Intelligence
- [x] Executive Business Overview (GMV vs Revenue separation, Repeat Rate, Punctuality, Cancellations, Review Score, Rule-based Business Briefing)
- [x] Sales Intelligence (category/seller/geography/payment decomposition, seasonality, Pareto 80/20, MAD anomaly markers)
- [x] Product Performance Intelligence (rankings, ABC × XYZ matrix, lifecycle stage, SKU comparison)
- [x] Custom Dashboard, Favorites, Notes & Export utilities (CSV, JSON, PNG, LaTeX, Print)

## Phase 3 — Customer Intelligence
- [x] Customer 360° pseudonymous profiles, timelines, RFM, recommendations
- [x] Customer Segmentation (RFM, K-Means, GMM, Hierarchical, DBSCAN, PCA projection, Silhouette/DBI/ARI stability, centroid-ranked labels)
- [x] Cohort & Retention Analysis (logo & revenue retention heatmaps with explicit `Immature` future cell handling)
- [x] Customer Journey & Funnel Analytics (`synthetic_commerce` & `ga4_merchandise` with Dataset Grain Guard on transaction-only datasets)

## Phase 4 — Predictive Analytics
- [x] Point-in-time Feature Store (`feature_store.py`)
- [x] Churn & Inactivity Prediction (Logistic baseline, RF, LightGBM, XGBoost, CalibratedClassifierCV, Lifelines Survival, SHAP explanations, strict `[T_min, T_cutoff]` vs `(T_cutoff, T_cutoff+H]` anti-leakage)
- [x] Customer Lifetime Value (BG/NBD + Gamma-Gamma with correlation independence check, GBDT, Historical baseline, Gross vs Margin-adjusted Net CLV)
- [x] Model Registry, Drift (PSI/KS), Champion-Challenger & Rollback

## Phase 5 — Recommendation Intelligence
- [x] Recommendation Lab (Popularity, Item-Item CF, TF-IDF Content, Matrix Factorization SVD, Sequential Markov, Hybrid, Cold-start, Precision/Recall/NDCG/MAP@K, Coverage, Diversity, Novelty)
- [x] Market Basket Analysis (`mlxtend` FP-Growth, support/confidence/lift) & Product Affinity Network
- [x] Next Purchase Timing, Category & Repeat Probability Prediction

## Phase 6 — Product Analytics & Experimentation
- [x] Experimentation Lab (MDE/Power/Sample Size, SRM Chi-square check, Two-proportion Z-test, CUPED, Sequential O'Brien-Fleming, Bayesian Beta-Binomial posterior)

## Phase 7 — Causal Marketing & Growth
- [x] Campaign Analytics (CAC, ROAS, attribution vs incrementality)
- [x] Audience Builder (AND/OR + exclusions, sensitive-attribute guard, export)
- [x] Uplift Modeling (S-Learner, T-Learner, X-Learner, Doubly Robust AIPW, Qini curve, AUUC on experimental/uplift datasets)
- [x] Promotion & Budget Optimization (`scipy.optimize` SLSQP) & Business Strategy Simulator (`SIMULATION`-badged)

## Phase 8 — Retail Operations & Product Analytics
- [x] Demand Forecasting (Naive, Seasonal Naive, ETS, LightGBM, Croston/SBA, rolling validation, MAE/WAPE/MASE)
- [x] Inventory Intelligence (ROP, Safety Stock, Days of Supply, Stockout Risk)
- [x] Delivery Intelligence (lead-time corridors, checkout-time Late-Delivery Risk classifier)
- [x] Seller Intelligence (Empirical-Bayes shrinkage scores, fulfillment rankings)
- [x] Geographic Analytics (MapLibre GL + GeoJSON state/country interactive map)
- [x] Payment, Pricing Elasticity (observational caveats) & Transaction Anomaly Review Queue (MAD Z-score, IsolationForest, LOF)

## Phase 9 & 10 — Review NLP, Automation & Portfolio Deliverables
- [x] Multilingual Review NLP (Portuguese/Indonesian/English TF-IDF + LogisticRegression, NMF topics, aspects, star-text audit)
- [x] Synthetic Commerce Studio UI (seeded generator + realized distribution summary)
- [x] API Management Center & Scheduler (connection tests, BigQuery dry-run guard, masked credentials, circuit breakers)
- [x] Reproducible benchmark script (`notebooks/run_portfolio_benchmarks.py`) generating empirical `docs/case_studies/*.md` & `docs/MODEL_REGISTRY.md`
- [x] Reproducible Power BI build package (`bi/powerbi/`)
- [x] Docker Compose, GitHub Actions CI, PWA manifest, WCAG 2.2 AA & live browser verification
