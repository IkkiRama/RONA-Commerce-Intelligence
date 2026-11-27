# Case Study 04 — A/B Experimentation, CUPED, Uplift & Strategy Simulation (`synthetic_commerce`)

> Provenance: `SYNTHETIC` / `SIMULATED` — generated deterministically (`seed=42`) because transaction-only public datasets lack randomized ad-exposure treatments and pre-experiment covariates.

## 1. A/B Test & CUPED Diagnostics
- SRM Check: χ² = `0.4813`, p = `0.487819` (SRM Detected: `False`)
- Conversion Lift: `36.4%` (p = `6e-06`)
- Bayesian P(Treatment > Control): `1.0`
- CUPED Variance Reduction: `9.53%`

## 2. Uplift Meta-Learners (30% Holdout)
| Learner | AUUC | Mean CATE | Top-20% ATE |
| :--- | ---: | ---: | ---: |
| S-Learner | 47.31 | 0.06702 | 0.1872 |
| X-Learner | 43.53 | 0.08335 | 0.2221 |
| T-Learner | 38.04 | 0.08526 | 0.1789 |
| Doubly Robust (AIPW) | 36.3 | 0.08355 | 0.1901 |

## 3. Strategy Simulation (1,000 Monte Carlo Draws)
| Strategy | Exp Net Profit ($) | Prob Profitable | Break-Even Orders |
| :--- | ---: | ---: | ---: |
| Retention Loyalty Program | -9005.77 | 0.0% | 555.6 |
| Market-Basket Cross-Sell | -5422.02 | 0.0% | 395.8 |
| Paid Customer Acquisition | -15651.61 | 0.1% | 761.9 |
| 90-Day Reactivation Offer | -5283.37 | 1.5% | 400.0 |
