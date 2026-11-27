from __future__ import annotations

from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

from app.warehouse.db import fetch_dicts, get_read_conn


def build_point_in_time_customer_features(
    dataset_id: str,
    horizon_days: int = 90,
    cutoff_date: str | None = None,
) -> dict[str, Any]:
    """
    Strictly compute customer behavioral features on [T_min, T_cutoff]
    and evaluate inactivity/repeat target exclusively on (T_cutoff, T_cutoff + horizon_days].
    Zero future-purchase leakage.
    """
    with get_read_conn() as conn:
        orders = fetch_dicts(
            conn,
            """
            SELECT
                o.order_id,
                o.customer_key,
                COALESCE(c.pseudo_id, o.customer_key) AS pseudo_id,
                CAST(o.ordered_at AS TIMESTAMP) AS ordered_at,
                o.net_merchandise_value,
                o.item_count,
                o.distinct_sku_count,
                o.freight_amount,
                o.contribution_margin_amount
            FROM fact_orders o
            LEFT JOIN dim_customer c ON c.dataset_id = o.dataset_id AND c.customer_key = o.customer_key
            WHERE o.dataset_id = ?
              AND NOT o.is_cancelled
              AND NOT o.is_anonymous_customer
              AND o.customer_key IS NOT NULL
            ORDER BY o.ordered_at ASC
            """,
            [dataset_id],
        )

    df = pd.DataFrame(orders)
    if df.empty or len(df) < 30:
        return {"supported": False, "reason": "Insufficient identified orders for temporal split.", "frame": pd.DataFrame()}

    df["ordered_at"] = pd.to_datetime(df["ordered_at"])
    min_dt = df["ordered_at"].min()
    max_dt = df["ordered_at"].max()
    total_span = (max_dt - min_dt).days
    if total_span < max(horizon_days + 30, 60):
        return {
            "supported": False,
            "reason": f"Dataset time span ({total_span}d) is shorter than cutoff + {horizon_days}d observation horizon.",
            "frame": pd.DataFrame(),
        }

    cutoff_dt = pd.to_datetime(cutoff_date) if cutoff_date else (max_dt - timedelta(days=horizon_days))
    horizon_end = cutoff_dt + timedelta(days=horizon_days)

    hist = df[df["ordered_at"] <= cutoff_dt].copy()
    fut = df[(df["ordered_at"] > cutoff_dt) & (df["ordered_at"] <= horizon_end)].copy()

    if hist.empty:
        return {"supported": False, "reason": "No historical orders before cutoff.", "frame": pd.DataFrame()}

    # Feature window strictly <= cutoff_dt
    hist_sorted = hist.sort_values(["customer_key", "ordered_at"])
    hist_sorted["prev_dt"] = hist_sorted.groupby("customer_key")["ordered_at"].shift(1)
    hist_sorted["gap_days"] = (hist_sorted["ordered_at"] - hist_sorted["prev_dt"]).dt.total_seconds() / 86400.0

    feat = (
        hist_sorted.groupby("customer_key", as_index=False)
        .agg(
            pseudo_id=("pseudo_id", "first"),
            first_dt=("ordered_at", "min"),
            last_dt=("ordered_at", "max"),
            hist_orders=("order_id", "count"),
            hist_spend=("net_merchandise_value", "sum"),
            hist_avg_order=("net_merchandise_value", "mean"),
            hist_std_order=("net_merchandise_value", "std"),
            hist_items=("item_count", "sum"),
            hist_skus=("distinct_sku_count", "mean"),
            avg_gap_days=("gap_days", "mean"),
            hist_margin=("contribution_margin_amount", "sum"),
        )
    )
    feat["recency_at_cutoff_days"] = ((cutoff_dt - feat["last_dt"]).dt.total_seconds() / 86400.0).clip(lower=0)
    feat["tenure_at_cutoff_days"] = ((cutoff_dt - feat["first_dt"]).dt.total_seconds() / 86400.0).clip(lower=1.0)
    feat["span_T_days"] = ((feat["last_dt"] - feat["first_dt"]).dt.total_seconds() / 86400.0).clip(lower=0.0)
    feat["hist_std_order"] = feat["hist_std_order"].fillna(0.0)
    feat["avg_gap_days"] = feat["avg_gap_days"].fillna(feat["tenure_at_cutoff_days"])
    feat["order_velocity_30d"] = feat["hist_orders"] / (feat["tenure_at_cutoff_days"] / 30.0)
    feat["spend_per_day"] = feat["hist_spend"] / feat["tenure_at_cutoff_days"]

    # Future horizon evaluation strictly > cutoff_dt
    fut_agg = (
        fut.groupby("customer_key", as_index=False)
        .agg(
            future_orders=("order_id", "count"),
            future_spend=("net_merchandise_value", "sum"),
            future_first_dt=("ordered_at", "min"),
        )
    )
    merged = feat.merge(fut_agg, on="customer_key", how="left")
    merged["future_orders"] = merged["future_orders"].fillna(0).astype(int)
    merged["future_spend"] = merged["future_spend"].fillna(0.0)
    merged["is_inactive_next_h"] = (merged["future_orders"] == 0).astype(int)
    merged["time_to_event_days"] = np.where(
        merged["future_orders"] > 0,
        ((merged["future_first_dt"] - cutoff_dt).dt.total_seconds() / 86400.0).clip(lower=0.5),
        float(horizon_days),
    )
    merged["event_observed"] = (merged["future_orders"] > 0).astype(int)

    return {
        "supported": True,
        "min_date": str(min_dt.date()),
        "cutoff_date": str(cutoff_dt.date()),
        "horizon_end": str(horizon_end.date()),
        "horizon_days": horizon_days,
        "feature_columns": [
            "recency_at_cutoff_days",
            "tenure_at_cutoff_days",
            "hist_orders",
            "hist_spend",
            "hist_avg_order",
            "hist_std_order",
            "hist_items",
            "hist_skus",
            "avg_gap_days",
            "order_velocity_30d",
            "spend_per_day",
        ],
        "frame": merged,
    }


def get_feature_store_catalog(dataset_id: str) -> dict[str, Any]:
    pit = build_point_in_time_customer_features(dataset_id, horizon_days=90)
    definitions = [
        {"name": "recency_at_cutoff_days", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Days elapsed between customer's last pre-cutoff order and T_cutoff."},
        {"name": "tenure_at_cutoff_days", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Days since customer's first pre-cutoff order."},
        {"name": "hist_orders", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "int", "description": "Count of valid non-cancelled orders up to T_cutoff."},
        {"name": "hist_spend", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Cumulative net merchandise value up to T_cutoff."},
        {"name": "hist_avg_order", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Mean order value up to T_cutoff."},
        {"name": "hist_std_order", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Order value standard deviation up to T_cutoff."},
        {"name": "avg_gap_days", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Mean inter-purchase interval in days."},
        {"name": "order_velocity_30d", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Orders per 30 active tenure days."},
        {"name": "spend_per_day", "grain": "customer", "window": "[T_min, T_cutoff]", "dtype": "float", "description": "Historical spend normalized by tenure days."},
    ]
    sample_rows = []
    if pit.get("supported") and not pit["frame"].empty:
        sample_df = pit["frame"][["pseudo_id"] + pit["feature_columns"][:6]].head(12).round(2)
        sample_rows = sample_df.to_dict("records")
    return {
        "supported": pit.get("supported", False),
        "cutoff_date": pit.get("cutoff_date"),
        "horizon_end": pit.get("horizon_end"),
        "total_entities": int(len(pit["frame"])) if pit.get("supported") else 0,
        "definitions": definitions,
        "sample": sample_rows,
    }
