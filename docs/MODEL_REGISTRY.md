# RONA Model Registry & Verified Benchmarks (`docs/MODEL_REGISTRY.md`)

> Populated from executed runs in `notebooks/run_portfolio_benchmarks.py` and logged dynamically into DuckDB `model_registry`.

| Task | Dataset | Algorithm | Evaluation Window / Protocol | Key Verified Metrics | Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Segmentation | `uci_retail_ii` | K-Means (`k=4`, log1p RFM) | Full identified buyers (`n=5,856`) | Silhouette `0.3656`, DBI `0.9379`, ARI `0.9611` | Dominated by UK wholesale giftware accounts |
| Segmentation | `olist_brazil` | K-Means (`k=4`, log1p RFM) | Sample (`n=15,000` of `94,990`) | Silhouette `0.3832`, DBI `0.7671` | ~97% single-order buyers limit frequency variance |
| Churn / Inactivity | `uci_retail_ii` | Calibrated LightGBM | Cutoff `2011-09-10`, `H=90d`, `n_test=1,315` | ROC-AUC `0.8137`, PR-AUC `0.8295`, Brier `0.1745` | Non-contractual inactivity != permanent churn |
| CLV | `uci_retail_ii` | HistGBDT vs BG/NBD | Cutoff `2011-06-12`, `H=180d` | GBDT MAE `£871.71` vs Mean MAE `£1,248.20` | Gross merchandise CLV only (no COGS) |
| Recommendation | `uci_retail_ii` | TruncatedSVD MF / Hybrid | Temporal last-order holdout (`n=600`) | SVD NDCG@8 `0.0793`, Coverage `69.78%` | Requires repeat buyers for personalized CF |
| Demand Forecasting | `uci_retail_ii` | LightGBM Lags | Rolling `28d` out-of-sample holdout | MAE `7,147.93`, WAPE `25.66%`, MASE `0.932` | Aggregate daily volume across all SKUs |
| Late Delivery Risk | `olist_brazil` | Checkout-Time Logistic | Stratified 25% holdout (`n=25,000`) | ROC-AUC `0.6426` (`8.06%` late rate) | Uses checkout-time features only (excludes carrier handoff) |
| Review NLP | `olist_brazil` | TF-IDF + LogisticRegression | Stratified 25% holdout (`n=12,000` PT) | Macro-F1 `0.6477` | Weak supervision via star ratings (`126` mismatches) |
| Uplift Modeling | `criteo_uplift` | S/T/X/AIPW Learners | 30% randomized holdout (`n=50,000`, `visit`) | S-Learner AUUC `181.62`, Top-20% ATE `0.0495` vs `0.01429` ATE | 50k reservoir sample from Criteo v2.1 Parquet shard |
| Uplift Modeling | `synthetic_commerce` | S/T/X/AIPW Learners | 30% randomized holdout (`n=3,000`) | S-Learner AUUC `47.31`, Top-20% X-Learner ATE `0.2221` | Synthetic randomized DGP (`seed=42`) |
