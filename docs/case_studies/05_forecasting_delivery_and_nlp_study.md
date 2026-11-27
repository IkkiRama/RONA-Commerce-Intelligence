# Case Study 05 — Demand Forecasting, Olist Delivery Risk & Portuguese Review NLP

## 1. UCI Online Retail II — 28-Day Rolling Unit Demand Forecast
| Model | MAE (Units) | WAPE % | MASE |
| :--- | ---: | ---: | ---: |
| LightGBM Lags | 7147.93 | 25.66% | 0.932 |
| Seasonal Naive (7d) | 7535.07 | 27.05% | 0.983 |
| Holt-Winters ETS | 7966.1 | 28.6% | 1.039 |
| Naive Baseline | 11798.71 | 42.35% | 1.539 |
| Croston-SBA (Intermittent) | 12678.2 | 45.51% | 1.654 |

## 2. Olist Brazil — Checkout-Time Late Delivery Classifier
- Sample Size: `25,000` | Observed Late Rate: `8.06%` | ROC-AUC: `0.6426`

## 3. Olist Brazil — Portuguese Customer Review NLP
- Sample Size: `12,000` Portuguese reviews (`pt`)
- TF-IDF + Balanced LogisticRegression Macro-F1 (weak star-rating supervision): `0.6477`
- Star vs Text Discrepancies in 25% holdout: `126`
