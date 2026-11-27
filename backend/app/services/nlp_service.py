from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

from app.schemas import ProvenanceEnvelope
from app.services.provenance import build_envelope
from app.warehouse.db import fetch_dicts, get_dataset_meta, get_read_conn

ASPECT_KEYWORDS = {
    "delivery_shipping": ["entrega", "prazo", "atraso", "correio", "frete", "chegou", "terlambat", "pengiriman", "kurir", "delivery", "shipping", "arrived", "late"],
    "product_quality": ["produto", "qualidade", "material", "defeito", "kualitas", "bahan", "rusak", "quality", "broken", "craftsmanship", "thin"],
    "packaging": ["embalagem", "caixa", "pengemasan", "kemasan", "rapi", "packaging", "box", "sealed", "dented"],
    "customer_service": ["atendimento", "vendedor", "resposta", "penjual", "respon", "seller", "service", "support"],
}


def run_review_nlp_intelligence(dataset_id: str, keyword: str | None = None) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    if not meta or not meta.get("supports_reviews"):
        return build_envelope(
            dataset_id,
            analytical_grain="customer_review",
            sample_size=0,
            methodology_note="No customer review text available in this dataset.",
            warnings=["Switch to Olist Brazilian E-Commerce (Portuguese reviews) or Synthetic Commerce Studio (ID/EN reviews)."],
            override_provenance="unavailable",
            data={"supported": False, "metrics": None, "topics": [], "aspects": [], "reviews": []},
        )

    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT review_id, rating, review_text, language_code, CAST(created_at AS DATE) AS review_date
            FROM fact_reviews
            WHERE dataset_id = ? AND review_text IS NOT NULL AND LENGTH(TRIM(review_text)) > 3
            ORDER BY created_at DESC
            LIMIT 12000
            """,
            [dataset_id],
        )
    df = pd.DataFrame(rows)
    if len(df) < 25:
        return build_envelope(dataset_id, analytical_grain="customer_review", sample_size=len(df), methodology_note="Insufficient written reviews for NLP modeling.", data={"supported": False, "metrics": None, "topics": [], "aspects": [], "reviews": []})

    df["clean_text"] = df["review_text"].astype(str).str.lower().str.replace(r"[^\w\s]", " ", regex=True).str.strip()
    df["weak_sentiment"] = np.where(df["rating"] >= 4, "positive", np.where(df["rating"] == 3, "neutral", "negative"))

    # TF-IDF + LogisticRegression baseline evaluated against weak star-rating labels
    vec = TfidfVectorizer(max_features=1200, ngram_range=(1, 2), min_df=2)
    X = vec.fit_transform(df["clean_text"])
    y = df["weak_sentiment"].values

    X_tr, X_te, y_tr, y_te, idx_tr, idx_te = train_test_split(
        X, y, np.arange(len(df)), test_size=0.25, stratify=y, random_state=42
    )
    clf = LogisticRegression(max_iter=500, class_weight="balanced")
    clf.fit(X_tr, y_tr)
    preds = clf.predict(X_te)
    macro_f1 = round(float(f1_score(y_te, preds, average="macro")), 4)
    labels_order = sorted(list(set(y)))
    cm = confusion_matrix(y_te, preds, labels=labels_order).tolist()

    # NMF Topic Discovery (4 interpretable topics)
    n_topics = min(4, max(2, len(df) // 50))
    nmf = NMF(n_components=n_topics, random_state=42, max_iter=300)
    W_topics = nmf.fit_transform(X)
    vocab = np.array(vec.get_feature_names_out())
    topics = []
    dom_topic = np.argmax(W_topics, axis=1)
    for t_idx, comp in enumerate(nmf.components_):
        top_terms = vocab[np.argsort(-comp)[:6]].tolist()
        t_mask = dom_topic == t_idx
        topics.append({
            "topic_id": t_idx + 1,
            "top_terms": top_terms,
            "review_count": int(t_mask.sum()),
            "avg_rating": round(float(df.loc[t_mask, "rating"].mean()), 2) if t_mask.sum() else 0.0,
        })

    # Aspect-based mention & average star score
    aspects = []
    for asp, kws in ASPECT_KEYWORDS.items():
        pattern = "|".join(re.escape(k) for k in kws)
        mask = df["clean_text"].str.contains(pattern, regex=True, na=False)
        cnt = int(mask.sum())
        aspects.append({
            "aspect": asp,
            "mentions": cnt,
            "share_pct": round((cnt / len(df)) * 100.0, 2),
            "avg_rating": round(float(df.loc[mask, "rating"].mean()), 2) if cnt else None,
            "negative_share_pct": round(float((df.loc[mask, "rating"] <= 2).mean() * 100.0), 1) if cnt else 0.0,
        })

    # Discrepancy audit: high rating (5*) with negative text prediction or 1* with positive text
    df_test = df.iloc[idx_te].copy()
    df_test["predicted_sentiment"] = preds
    discrepancies = int(((df_test["rating"] >= 4) & (df_test["predicted_sentiment"] == "negative")).sum() + ((df_test["rating"] <= 2) & (df_test["predicted_sentiment"] == "positive")).sum())

    view_df = df.copy()
    if keyword:
        view_df = view_df[view_df["clean_text"].str.contains(keyword.lower(), regex=False, na=False)]
    view_df["review_date"] = view_df["review_date"].astype(str)
    sample_reviews = view_df[["review_id", "rating", "language_code", "review_date", "review_text"]].head(25).to_dict("records")

    return build_envelope(
        dataset_id,
        analytical_grain="written_customer_review",
        sample_size=len(df),
        methodology_note="Multilingual TF-IDF + LogisticRegression classifier and NMF topic extraction supporting Portuguese (Olist), Indonesian, and English.",
        warnings=[
            "Star ratings are weak supervision proxies for sentiment, not gold-standard human annotations.",
            f"Detected {discrepancies} star-vs-text sentiment discrepancies in the 25% test split.",
        ],
        data={
            "supported": True,
            "languages": df["language_code"].value_counts().to_dict(),
            "sentiment_distribution": df["weak_sentiment"].value_counts().to_dict(),
            "classifier": {
                "model": "TF-IDF + Balanced LogisticRegression",
                "macro_f1": macro_f1,
                "labels": labels_order,
                "confusion_matrix": cm,
                "star_text_discrepancies": discrepancies,
            },
            "topics": topics,
            "aspects": aspects,
            "reviews": sample_reviews,
        },
    )
