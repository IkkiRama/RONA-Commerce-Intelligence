# Case Study 01 — Customer Segmentation & Commercial Health (UCI & Olist)

All metrics below were computed directly from `data/warehouse/rona.duckdb` without synthetic mixing.

## 1. Dataset Summaries
- **UCI Online Retail II (`empirical`, GBP)**: 41,403 valid orders, GMV £20,125,839.17, repeat rate 72.3% across 5,856 identified buyers.
- **Olist Brazilian E-Commerce (`empirical`, BRL)**: 98,207 valid orders, GMV R\$15,740,216.93, repeat rate 3.04% across 94,990 deduplicated buyers (`customer_unique_id`).

## 2. UCI Online Retail II — K-Means (k=4) Cluster Diagnostics
- Silhouette Score: `0.3656`
- Davies-Bouldin Index: `0.9379`
- Bootstrap Stability ARI: `0.9611`

| Segment | Buyers | Buyer Share | Revenue Share | Avg Recency (d) | Avg Frequency | Avg Spend (GBP) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Champions | 1108 | 18.92% | 72.06% | 25.03 | 19.9 | 11347.32 |
| Loyal Customers | 1470 | 25.1% | 17.95% | 207.81 | 5.43 | 2130.95 |
| Potential Loyalists | 1223 | 20.88% | 5.89% | 27.48 | 2.99 | 840.87 |
| Price-Sensitive / Moderate | 2055 | 35.09% | 4.09% | 391.17 | 1.42 | 347.34 |

## 3. Olist Brazil — K-Means (k=4) Cluster Diagnostics
- Silhouette Score: `0.3832` | Davies-Bouldin: `0.7671`
