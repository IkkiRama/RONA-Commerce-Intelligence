from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from app.schemas import ProvenanceEnvelope
from app.services.provenance import build_envelope
from app.warehouse.db import fetch_dicts, get_dataset_meta, get_read_conn


def _load_rfm_dataframe(dataset_id: str) -> pd.DataFrame:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            WITH ref AS (
                SELECT MAX(CAST(ordered_at AS DATE)) AS max_dt
                FROM fact_orders
                WHERE dataset_id = ? AND NOT is_cancelled
            )
            SELECT
                o.customer_key,
                COALESCE(c.pseudo_id, o.customer_key) AS pseudo_id,
                COALESCE(c.state, 'Unknown') AS state,
                COALESCE(c.country, 'Unknown') AS country,
                DATE_DIFF('day', MAX(CAST(o.ordered_at AS DATE)), ref.max_dt) AS recency_days,
                COUNT(DISTINCT o.order_id) AS frequency,
                SUM(o.net_merchandise_value) AS monetary,
                AVG(o.net_merchandise_value) AS avg_order_value,
                MIN(CAST(o.ordered_at AS DATE)) AS first_order_date,
                MAX(CAST(o.ordered_at AS DATE)) AS last_order_date
            FROM fact_orders o
            CROSS JOIN ref
            LEFT JOIN dim_customer c ON c.dataset_id = o.dataset_id AND c.customer_key = o.customer_key
            WHERE o.dataset_id = ? AND NOT o.is_cancelled AND NOT o.is_anonymous_customer AND o.customer_key IS NOT NULL
            GROUP BY o.customer_key, c.pseudo_id, c.state, c.country, ref.max_dt
            """,
            [dataset_id, dataset_id],
        )
    return pd.DataFrame(rows)


def _assign_rfm_labels(df: pd.DataFrame, cluster_col: str = "cluster_id") -> dict[int, str]:
    """Assign meaningful segment labels ONLY after ranking actual cluster R/F/M centroids."""
    if df.empty:
        return {}
    centroids = (
        df.groupby(cluster_col, as_index=False)
        .agg(r=("recency_days", "mean"), f=("frequency", "mean"), m=("monetary", "mean"))
    )
    # Score: lower recency is better (+), higher frequency & monetary is better (+)
    centroids["score"] = (
        (-centroids["r"]).rank(pct=True) * 0.35
        + centroids["f"].rank(pct=True) * 0.35
        + centroids["m"].rank(pct=True) * 0.30
    )
    centroids = centroids.sort_values("score", ascending=False).reset_index(drop=True)
    label_palette = [
        "Champions",
        "Loyal Customers",
        "Potential Loyalists",
        "Price-Sensitive / Moderate",
        "At-Risk Customers",
        "Inactive / Hibernating",
    ]
    mapping: dict[int, str] = {}
    for idx, row in centroids.iterrows():
        cid = int(row[cluster_col])
        if cid == -1:
            mapping[cid] = "Outlier / Noise (DBSCAN)"
        else:
            mapping[cid] = label_palette[min(idx, len(label_palette) - 1)]
    return mapping


def run_customer_segmentation(
    dataset_id: str,
    algorithm: str = "kmeans",
    n_clusters: int = 4,
) -> ProvenanceEnvelope:
    df = _load_rfm_dataframe(dataset_id)
    if len(df) < 12:
        return build_envelope(
            dataset_id,
            analytical_grain="customer",
            sample_size=len(df),
            methodology_note="Insufficient identified customers for clustering.",
            data={"profiles": [], "scatter": [], "metrics": {}},
        )

    # Cap fit sample at 15,000 for snappy interactive latency, assign full dataset via centroids/predict where applicable
    work = df.copy()
    if len(work) > 15000:
        work = work.sample(n=15000, random_state=42).reset_index(drop=True)

    feats = np.column_stack([
        np.log1p(np.maximum(work["recency_days"].astype(float), 0)),
        np.log1p(np.maximum(work["frequency"].astype(float), 0)),
        np.log1p(np.maximum(work["monetary"].astype(float), 0)),
    ])
    X = StandardScaler().fit_transform(feats)

    k = max(2, min(int(n_clusters), 6))
    algo = algorithm.lower()
    if algo == "rfm":
        r_q = pd.qcut(-work["recency_days"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
        f_q = pd.qcut(work["frequency"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
        m_q = pd.qcut(work["monetary"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
        rfm_sum = r_q + f_q + m_q
        labels = np.where(rfm_sum >= 10, 0, np.where(rfm_sum >= 8, 1, np.where(rfm_sum >= 5, 2, 3)))
    elif algo == "gmm":
        labels = GaussianMixture(n_components=k, random_state=42).fit_predict(X)
    elif algo == "hierarchical":
        fit_n = min(len(X), 3500)
        if fit_n < len(X):
            work = work.iloc[:fit_n].copy()
            X = X[:fit_n]
        labels = AgglomerativeClustering(n_clusters=k).fit_predict(X)
    elif algo == "dbscan":
        fit_n = min(len(X), 5000)
        if fit_n < len(X):
            work = work.iloc[:fit_n].copy()
            X = X[:fit_n]
        labels = DBSCAN(eps=0.55, min_samples=15).fit_predict(X)
    else:
        algo = "kmeans"
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        labels = km.fit_predict(X)

    work["cluster_id"] = labels
    name_map = _assign_rfm_labels(work, "cluster_id")
    work["segment_name"] = work["cluster_id"].map(name_map)

    # Metrics
    valid_mask = labels != -1
    unique_valid = set(labels[valid_mask])
    sil = None
    dbi = None
    stability_ari = None
    if len(unique_valid) >= 2 and int(valid_mask.sum()) > len(unique_valid) + 2:
        sample_m = min(int(valid_mask.sum()), 4000)
        X_m = X[valid_mask][:sample_m]
        L_m = labels[valid_mask][:sample_m]
        sil = round(float(silhouette_score(X_m, L_m)), 4)
        dbi = round(float(davies_bouldin_score(X_m, L_m)), 4)
        if algo == "kmeans":
            km_b = KMeans(n_clusters=k, n_init=10, random_state=99).fit_predict(X_m)
            stability_ari = round(float(adjusted_rand_score(L_m, km_b)), 4)

    # 2D PCA projection for scatter plot (bounded 450 points for responsive rendering)
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    work["pca_1"] = np.round(coords[:, 0], 3)
    work["pca_2"] = np.round(coords[:, 1], 3)

    total_rev = float(work["monetary"].sum()) or 1.0
    profiles = (
        work.groupby(["cluster_id", "segment_name"], as_index=False)
        .agg(
            customers=("customer_key", "count"),
            avg_recency=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_monetary=("monetary", "sum"),
        )
        .sort_values("avg_monetary", ascending=False)
    )
    profiles["customer_share_pct"] = (profiles["customers"] / len(work) * 100.0).round(2)
    profiles["revenue_share_pct"] = (profiles["total_monetary"] / total_rev * 100.0).round(2)
    for col in ("avg_recency", "avg_frequency", "avg_monetary", "total_monetary"):
        profiles[col] = profiles[col].round(2)

    scatter_df = work.sample(n=min(450, len(work)), random_state=42)
    scatter = scatter_df[
        ["pseudo_id", "segment_name", "cluster_id", "pca_1", "pca_2", "recency_days", "frequency", "monetary"]
    ].to_dict("records")

    return build_envelope(
        dataset_id,
        analytical_grain="identified_customer",
        sample_size=int(len(work)),
        methodology_note="Cluster labels are assigned only after inspecting empirical R/F/M centroid rankings. Features use log1p + standard scaling with 2D PCA projection.",
        data={
            "algorithm": algo,
            "n_clusters": int(len(unique_valid)),
            "metrics": {
                "silhouette_score": sil,
                "davies_bouldin_index": dbi,
                "stability_ari": stability_ari,
                "pca_explained_variance": [round(float(v), 4) for v in pca.explained_variance_ratio_],
            },
            "profiles": profiles.to_dict("records"),
            "scatter": scatter,
        },
    )


def list_customers_360(dataset_id: str, limit: int = 50, search: str | None = None) -> ProvenanceEnvelope:
    df = _load_rfm_dataframe(dataset_id)
    if df.empty:
        return build_envelope(dataset_id, analytical_grain="identified_customer", sample_size=0, methodology_note="No identified customers.", data={"customers": []})
    if search:
        df = df[df["pseudo_id"].str.contains(search, case=False, na=False)]
    df = df.sort_values("monetary", ascending=False).head(limit).copy()
    df["monetary"] = df["monetary"].round(2)
    df["avg_order_value"] = df["avg_order_value"].round(2)
    df["first_order_date"] = df["first_order_date"].astype(str)
    df["last_order_date"] = df["last_order_date"].astype(str)
    return build_envelope(
        dataset_id,
        analytical_grain="identified_customer",
        sample_size=int(len(df)),
        methodology_note="Pseudonymous buyer profiles (never raw PII) ranked by realized net merchandise spend.",
        data={"customers": df.to_dict("records")},
    )


def get_customer_360_detail(dataset_id: str, customer_key: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        cust = fetch_dicts(
            conn,
            "SELECT * FROM dim_customer WHERE dataset_id = ? AND customer_key = ?",
            [dataset_id, customer_key],
        )
        orders = fetch_dicts(
            conn,
            """
            SELECT order_id, order_status, ordered_at, delivered_at, item_count, net_merchandise_value, freight_amount, is_cancelled
            FROM fact_orders
            WHERE dataset_id = ? AND customer_key = ?
            ORDER BY ordered_at DESC
            LIMIT 50
            """,
            [dataset_id, customer_key],
        )
        cats = fetch_dicts(
            conn,
            """
            SELECT COALESCE(p.category_name, 'Uncategorized') AS category, COUNT(*) AS lines, SUM(i.gross_amount) AS spend
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE o.dataset_id = ? AND o.customer_key = ? AND NOT o.is_cancelled AND NOT i.is_cancelled
            GROUP BY 1
            ORDER BY spend DESC
            """,
            [dataset_id, customer_key],
        )
        reviews = fetch_dicts(
            conn,
            "SELECT review_id, rating, review_text, language_code, created_at FROM fact_reviews WHERE dataset_id = ? AND customer_key = ? ORDER BY created_at DESC LIMIT 10",
            [dataset_id, customer_key],
        )
        recs = fetch_dicts(
            conn,
            """
            WITH bought AS (
                SELECT DISTINCT i.product_key
                FROM fact_order_items i
                JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
                WHERE o.dataset_id = ? AND o.customer_key = ?
            ),
            pop AS (
                SELECT i.product_key, COALESCE(p.product_name, i.product_key) AS product_name, COALESCE(p.category_name, 'General') AS category_name, COUNT(*) AS buyers
                FROM fact_order_items i
                LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
                WHERE i.dataset_id = ? AND NOT i.is_cancelled
                GROUP BY 1, 2, 3
                ORDER BY buyers DESC
                LIMIT 25
            )
            SELECT * FROM pop WHERE product_key NOT IN (SELECT product_key FROM bought) LIMIT 5
            """,
            [dataset_id, customer_key, dataset_id],
        )

    for o in orders:
        for k in ("ordered_at", "delivered_at"):
            if o.get(k) is not None and hasattr(o[k], "isoformat"):
                o[k] = o[k].isoformat()
    for r in reviews:
        if r.get("created_at") is not None and hasattr(r["created_at"], "isoformat"):
            r["created_at"] = r["created_at"].isoformat()

    total_spend = sum(float(o["net_merchandise_value"] or 0) for o in orders if not o["is_cancelled"])
    valid_cnt = sum(1 for o in orders if not o["is_cancelled"])
    profile = cust[0] if cust else {"customer_key": customer_key, "pseudo_id": customer_key}
    if profile.get("first_order_date") is not None and hasattr(profile["first_order_date"], "isoformat"):
        profile["first_order_date"] = profile["first_order_date"].isoformat()

    return build_envelope(
        dataset_id,
        analytical_grain="single_pseudonymous_customer",
        sample_size=len(orders),
        methodology_note="Timeline, category affinities, and candidate unpurchased recommendations for a single pseudonymous buyer.",
        data={
            "profile": profile,
            "summary": {
                "valid_orders": valid_cnt,
                "total_spend": round(total_spend, 2),
                "avg_order_value": round(total_spend / max(valid_cnt, 1), 2),
            },
            "orders": orders,
            "preferred_categories": cats,
            "reviews": reviews,
            "recommended_next_products": recs,
        },
    )


def get_cohorts_and_retention(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            WITH cust_ord AS (
                SELECT
                    customer_key,
                    DATE_TRUNC('month', ordered_at) AS order_month,
                    net_merchandise_value
                FROM fact_orders
                WHERE dataset_id = ? AND NOT is_cancelled AND NOT is_anonymous_customer AND customer_key IS NOT NULL
            ),
            first_m AS (
                SELECT customer_key, MIN(order_month) AS cohort_month
                FROM cust_ord
                GROUP BY customer_key
            ),
            max_m AS (
                SELECT MAX(order_month) AS max_month FROM cust_ord
            )
            SELECT
                STRFTIME(f.cohort_month, '%Y-%m') AS cohort_month,
                CAST(DATE_DIFF('month', f.cohort_month, c.order_month) AS INTEGER) AS month_offset,
                CAST(DATE_DIFF('month', f.cohort_month, m.max_month) AS INTEGER) AS max_observable_offset,
                COUNT(DISTINCT c.customer_key) AS active_buyers,
                SUM(c.net_merchandise_value) AS cohort_revenue
            FROM cust_ord c
            JOIN first_m f ON f.customer_key = c.customer_key
            CROSS JOIN max_m m
            GROUP BY 1, 2, 3
            ORDER BY 1, 2
            """,
            [dataset_id],
        )

    if not rows:
        return build_envelope(
            dataset_id,
            analytical_grain="acquisition_cohort_month",
            sample_size=0,
            methodology_note="No cohort data available.",
            data={"cohorts": [], "retention_curve": []},
        )

    df = pd.DataFrame(rows)
    base = df[df["month_offset"] == 0][["cohort_month", "active_buyers", "cohort_revenue"]].rename(
        columns={"active_buyers": "cohort_size", "cohort_revenue": "base_revenue"}
    )
    df = df.merge(base, on="cohort_month", how="left")
    df["retention_pct"] = (df["active_buyers"] / df["cohort_size"] * 100.0).round(2)
    df["revenue_retention_pct"] = (df["cohort_revenue"] / df["base_revenue"].replace(0, np.nan) * 100.0).fillna(0.0).round(2)

    # Keep latest 12 cohorts and offsets 0..11, explicitly marking unelapsed future cells as null (Immature)
    cohorts_sorted = sorted(df["cohort_month"].unique())[-12:]
    heatmap_rows = []
    for cm in cohorts_sorted:
        sub = df[df["cohort_month"] == cm]
        c_size = int(sub["cohort_size"].iloc[0])
        max_obs = int(sub["max_observable_offset"].iloc[0])
        offset_map = sub.set_index("month_offset").to_dict("index")
        cells = []
        for off in range(12):
            if off > max_obs:
                cells.append({"offset": off, "status": "immature", "retention_pct": None, "revenue_retention_pct": None, "active_buyers": None})
            elif off in offset_map:
                cells.append({
                    "offset": off,
                    "status": "observed",
                    "retention_pct": float(offset_map[off]["retention_pct"]),
                    "revenue_retention_pct": float(offset_map[off]["revenue_retention_pct"]),
                    "active_buyers": int(offset_map[off]["active_buyers"]),
                })
            else:
                cells.append({"offset": off, "status": "observed", "retention_pct": 0.0, "revenue_retention_pct": 0.0, "active_buyers": 0})
        heatmap_rows.append({"cohort_month": cm, "cohort_size": c_size, "cells": cells})

    curve = (
        df[df["month_offset"] <= 11]
        .groupby("month_offset", as_index=False)
        .agg(
            avg_retention_pct=("retention_pct", "mean"),
            avg_revenue_retention_pct=("revenue_retention_pct", "mean"),
        )
        .round(2)
        .to_dict("records")
    )

    return build_envelope(
        dataset_id,
        analytical_grain="acquisition_cohort_month",
        sample_size=int(base["cohort_size"].sum()),
        methodology_note="Denominators count identified customers per acquisition month. Unelapsed future cohort offsets are explicitly null ('immature'), never reported as 0%.",
        data={
            "cohorts": heatmap_rows,
            "retention_curve": curve,
        },
    )


def get_customer_journey(dataset_id: str) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    if not meta or not meta.get("supports_events"):
        return build_envelope(
            dataset_id,
            analytical_grain="session_and_event",
            sample_size=0,
            methodology_note="Funnel and path analytics require event-level telemetry (view_item, add_to_cart, begin_checkout, purchase).",
            warnings=["This transaction-only dataset has no clickstream or cart events. RONA never fabricates website visits from order tables. Switch to Synthetic Commerce Studio or Google GA4 Sample."],
            override_provenance="unavailable",
            data={"supported": False, "funnel": [], "sankey": {"nodes": [], "links": []}, "channels": []},
        )

    with get_read_conn() as conn:
        funnel_rows = fetch_dicts(
            conn,
            """
            SELECT event_name, COUNT(DISTINCT session_id) AS sessions, COUNT(*) AS events
            FROM fact_events
            WHERE dataset_id = ?
            GROUP BY event_name
            """,
            [dataset_id],
        )
        by_device = fetch_dicts(
            conn,
            """
            SELECT
                device_category,
                COUNT(*) AS sessions,
                SUM(CASE WHEN converted THEN 1 ELSE 0 END) AS converted_sessions,
                AVG(duration_seconds) AS avg_duration_s
            FROM fact_sessions
            WHERE dataset_id = ?
            GROUP BY 1
            ORDER BY sessions DESC
            """,
            [dataset_id],
        )

    order_steps = ["session_start", "view_item", "add_to_cart", "begin_checkout", "purchase"]
    step_map = {r["event_name"]: r for r in funnel_rows}
    top_sess = max((step_map.get("session_start", {}).get("sessions", 0)), 1)
    funnel = []
    prev_sess = top_sess
    for step in order_steps:
        s_cnt = int(step_map.get(step, {}).get("sessions", 0))
        funnel.append({
            "step": step,
            "sessions": s_cnt,
            "events": int(step_map.get(step, {}).get("events", 0)),
            "conversion_from_top_pct": round((s_cnt / top_sess) * 100.0, 2),
            "step_conversion_pct": round((s_cnt / max(prev_sess, 1)) * 100.0, 2),
        })
        prev_sess = max(s_cnt, 1)

    sankey_nodes = [{"name": s} for s in order_steps] + [{"name": "Drop-off"}]
    sankey_links = []
    for i in range(len(order_steps) - 1):
        curr_n = funnel[i]["sessions"]
        next_n = funnel[i + 1]["sessions"]
        if next_n > 0:
            sankey_links.append({"source": order_steps[i], "target": order_steps[i + 1], "value": next_n})
        drop = max(0, curr_n - next_n)
        if drop > 0:
            sankey_links.append({"source": order_steps[i], "target": "Drop-off", "value": drop})

    for d in by_device:
        d["conversion_rate_pct"] = round((int(d["converted_sessions"]) / max(int(d["sessions"]), 1)) * 100.0, 2)
        d["avg_duration_s"] = round(float(d["avg_duration_s"] or 0.0), 1)

    return build_envelope(
        dataset_id,
        analytical_grain="session_and_event",
        sample_size=top_sess,
        methodology_note="Funnel computed on distinct session progression across event_name stages.",
        data={
            "supported": True,
            "funnel": funnel,
            "sankey": {"nodes": sankey_nodes, "links": sankey_links},
            "devices": by_device,
        },
    )
