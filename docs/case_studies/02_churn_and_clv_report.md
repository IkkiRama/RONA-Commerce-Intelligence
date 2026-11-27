# Case Study 02 — Temporal Churn/Inactivity & CLV Modeling (UCI Online Retail II)

## 1. Non-Contractual Inactivity Prediction (H = 90 days)
- Cutoff Date: `2011-09-10` -> Horizon End: `2011-12-09`
- Holdout Inactive Rate: `56.47%` (n_test = `1315`)
- Calibrated LightGBM ROC-AUC: `0.8137` (Logistic baseline: `0.806`)
- Calibrated LightGBM PR-AUC: `0.8295` | Brier Score: `0.1745`

### Top SHAP Risk Drivers
- `recency_at_cutoff_days`: mean |SHAP| = `0.4981` (26.3%)
- `order_velocity_30d`: mean |SHAP| = `0.4414` (23.3%)
- `hist_items`: mean |SHAP| = `0.174` (9.2%)
- `hist_std_order`: mean |SHAP| = `0.1303` (6.9%)
- `hist_spend`: mean |SHAP| = `0.1173` (6.2%)
- `avg_gap_days`: mean |SHAP| = `0.1067` (5.6%)

## 2. Customer Lifetime Value (BG/NBD + Gamma-Gamma vs GBDT, H = 180 days)
- Repeat Buyer Share: `68.78%` | Freq-Monetary Pearson r: `0.1025`
- GBDT Holdout MAE: `£871.71` | BG/NBD MAE: `£1032.8` | Mean Baseline MAE: `£1248.2`
- Aggregate Holdout Calibration: Actual `£1,183,126.54` vs GBDT `£1,371,691.44` vs BG/NBD `£176,902.55`
