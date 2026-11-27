# Case Study 04 — A/B Experimentation, CUPED, Uplift & Strategy Simulation

## 1. Criteo Uplift v2.1 Empirical Sample (`experimental`, n=50,000, target=`visit`)
- Overall Empirical Visit ATE: `0.01429`
| Learner | AUUC | Mean CATE | Top-20% ATE |
| :--- | ---: | ---: | ---: |
| S-Learner | 181.62 | 0.00536 | 0.0495 |
| T-Learner | 158.47 | 0.01187 | 0.0429 |
| Doubly Robust (AIPW) | 145.95 | 0.01067 | 0.0392 |
| X-Learner | 136.83 | 0.00929 | 0.0257 |

## 2. Synthetic Commerce Studio — A/B Test & CUPED Diagnostics (`synthetic`, `seed=42`)
- SRM Check: χ² = `0.4813`, p = `0.487819` (SRM Detected: `False`)
- Conversion Lift: `36.4%` (p = `6e-06`)
- Bayesian P(Treatment > Control): `1.0`
- CUPED Variance Reduction: `9.53%`

### Synthetic Uplift Meta-Learners (30% Holdout)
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
