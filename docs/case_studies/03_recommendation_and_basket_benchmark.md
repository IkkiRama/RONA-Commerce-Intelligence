# Case Study 03 — Recommendation Benchmark & Market Basket Analysis (UCI Online Retail II)

Evaluated on `600` repeat buyers holding out each buyer's latest order.

| Model | Precision@8 | Recall@8 | NDCG@8 | MAP@8 | Coverage % | Diversity | Novelty |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| popularity | 0.0425 | 0.0455 | 0.0502 | 0.0222 | 4.67% | 0.623 | 7.517 |
| item_cf | 0.058 | 0.0597 | 0.072 | 0.0361 | 57.78% | 0.418 | 8.139 |
| content_tfidf | 0.0385 | 0.0335 | 0.0448 | 0.0205 | 73.78% | 0.2195 | 8.885 |
| matrix_factorization | 0.062 | 0.0654 | 0.0793 | 0.0398 | 69.78% | 0.407 | 8.459 |
| sequential | 0.0375 | 0.0331 | 0.0497 | 0.0245 | 85.11% | 0.443 | 8.358 |
| hybrid | 0.057 | 0.0622 | 0.0754 | 0.0384 | 64.22% | 0.379 | 8.32 |

## Top FP-Growth Association Rules (Co-Occurrence Only)
| Antecedent | Consequent | Support | Confidence | Lift |
| :--- | :--- | ---: | ---: | ---: |
| HAND WARMER BIRD DESIGN, HAND WARMER OWL DESIGN | HAND WARMER SCOTTY DOG DESIGN | 0.0183 | 0.6842 | 15.826 |
| HAND WARMER SCOTTY DOG DESIGN | HAND WARMER BIRD DESIGN, HAND WARMER OWL DESIGN | 0.0183 | 0.4239 | 15.826 |
| GREEN REGENCY TEACUP AND SAUCER, REGENCY CAKESTAND 3 TIER | ROSES REGENCY TEACUP AND SAUCER | 0.0174 | 0.8043 | 15.56 |
| ROSES REGENCY TEACUP AND SAUCER | GREEN REGENCY TEACUP AND SAUCER, REGENCY CAKESTAND 3 TIER | 0.0174 | 0.3364 | 15.56 |
| HAND WARMER SCOTTY DOG DESIGN, Unspecified Giftware | HAND WARMER OWL DESIGN | 0.0216 | 0.807 | 15.333 |
| HAND WARMER OWL DESIGN | HAND WARMER SCOTTY DOG DESIGN, Unspecified Giftware | 0.0216 | 0.4107 | 15.333 |
| REGENCY CAKESTAND 3 TIER, ROSES REGENCY TEACUP AND SAUCER | GREEN REGENCY TEACUP AND SAUCER | 0.0174 | 0.6491 | 14.853 |
| GREEN REGENCY TEACUP AND SAUCER | REGENCY CAKESTAND 3 TIER, ROSES REGENCY TEACUP AND SAUCER | 0.0174 | 0.3978 | 14.853 |
| HAND WARMER SCOTTY DOG DESIGN | HAND WARMER BIRD DESIGN, Unspecified Giftware | 0.0164 | 0.3804 | 14.719 |
| HAND WARMER BIRD DESIGN, Unspecified Giftware | HAND WARMER SCOTTY DOG DESIGN | 0.0164 | 0.6364 | 14.719 |
