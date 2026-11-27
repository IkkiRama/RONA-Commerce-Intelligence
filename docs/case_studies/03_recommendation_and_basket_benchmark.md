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
| ALARM CLOCK BAKELIKE RED | ALARM CLOCK BAKELIKE GREEN | 0.0271 | 0.6517 | 15.517 |
| ALARM CLOCK BAKELIKE GREEN | ALARM CLOCK BAKELIKE RED | 0.0271 | 0.6444 | 15.517 |
| HAND WARMER SCOTTY DOG DESIGN | HAND WARMER BIRD DESIGN, HAND WARMER OWL DESIGN | 0.0201 | 0.4388 | 15.415 |
| HAND WARMER BIRD DESIGN, HAND WARMER OWL DESIGN | HAND WARMER SCOTTY DOG DESIGN | 0.0201 | 0.7049 | 15.415 |
| GREEN REGENCY TEACUP AND SAUCER, REGENCY CAKESTAND 3 TIER | ROSES REGENCY TEACUP AND SAUCER | 0.0177 | 0.8085 | 15.199 |
| ROSES REGENCY TEACUP AND SAUCER | GREEN REGENCY TEACUP AND SAUCER, REGENCY CAKESTAND 3 TIER | 0.0177 | 0.3333 | 15.199 |
| HAND WARMER SCOTTY DOG DESIGN, Unspecified Giftware | HAND WARMER OWL DESIGN | 0.0219 | 0.8103 | 14.97 |
| HAND WARMER OWL DESIGN | HAND WARMER SCOTTY DOG DESIGN, Unspecified Giftware | 0.0219 | 0.4052 | 14.97 |
| HAND WARMER OWL DESIGN, HAND WARMER SCOTTY DOG DESIGN | HAND WARMER BIRD DESIGN | 0.0201 | 0.6418 | 14.327 |
| HAND WARMER BIRD DESIGN | HAND WARMER OWL DESIGN, HAND WARMER SCOTTY DOG DESIGN | 0.0201 | 0.4479 | 14.327 |
