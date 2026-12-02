from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from app.config import get_settings
from app.services.feature_store import build_point_in_time_customer_features
from app.warehouse.db import fetch_dicts, get_read_conn, get_write_conn


def register_model_version(
    *,
    dataset_id: str,
    task_type: str,
    algorithm: str,
    metrics: dict[str, Any],
    params: dict[str, Any],
    feature_names: list[str],
    limitations: str,
    cutoff_date: str | None = None,
    horizon_days: int | None = None,
    promote: bool = False,
) -> dict[str, Any]:
    model_id = f"MDL-{uuid.uuid4().hex[:8].upper()}"
    version = datetime.now(timezone.utc).strftime("v%Y%m%d.%H%M%S")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with get_write_conn() as conn:
        if promote:
            conn.execute(
                "UPDATE model_registry SET is_champion = FALSE WHERE dataset_id = ? AND task_type = ?",
                [dataset_id, task_type],
            )
        conn.execute(
            """
            INSERT INTO model_registry (
                model_id, dataset_id, task_type, algorithm, version, is_champion,
                cutoff_date, horizon_days, metrics_json, params_json, feature_names_json,
                limitations, artifact_path, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            [
                model_id,
                dataset_id,
                task_type,
                algorithm,
                version,
                promote,
                cutoff_date,
                horizon_days,
                json.dumps(metrics),
                json.dumps(params),
                json.dumps(feature_names),
                limitations,
                now,
            ],
        )
    return {"model_id": model_id, "version": version, "is_champion": promote}


def list_model_registry(dataset_id: str | None = None) -> list[dict[str, Any]]:
    with get_read_conn() as conn:
        if dataset_id:
            rows = fetch_dicts(
                conn,
                "SELECT * FROM model_registry WHERE dataset_id = ? ORDER BY created_at DESC LIMIT 50",
                [dataset_id],
            )
        else:
            rows = fetch_dicts(conn, "SELECT * FROM model_registry ORDER BY created_at DESC LIMIT 50")
    for r in rows:
        r["metrics"] = json.loads(r.pop("metrics_json", "{}") or "{}")
        r["params"] = json.loads(r.pop("params_json", "{}") or "{}")
        r["feature_names"] = json.loads(r.pop("feature_names_json", "[]") or "[]")
        for k in ("cutoff_date", "created_at"):
            if r.get(k) is not None and hasattr(r[k], "isoformat"):
                r[k] = r[k].isoformat()
    return rows


def promote_or_rollback_model(model_id: str) -> dict[str, Any]:
    with get_write_conn() as conn:
        rows = fetch_dicts(conn, "SELECT dataset_id, task_type FROM model_registry WHERE model_id = ?", [model_id])
        if not rows:
            raise ValueError(f"Model {model_id} not found.")
        ds_id = rows[0]["dataset_id"]
        tt = rows[0]["task_type"]
        conn.execute("UPDATE model_registry SET is_champion = FALSE WHERE dataset_id = ? AND task_type = ?", [ds_id, tt])
        conn.execute("UPDATE model_registry SET is_champion = TRUE WHERE model_id = ?", [model_id])
    return {"model_id": model_id, "dataset_id": ds_id, "task_type": tt, "is_champion": True}


def train_and_register_candidate(
    dataset_id: str,
    task_type: str = "churn_inactivity",
    algorithm: str = "lightgbm",
    horizon_days: int = 90,
    promote: bool = False,
) -> dict[str, Any]:
    """Train a bounded candidate model on the active dataset, log it in model_registry, and compare with champion."""
    from app.services.predictive_service import run_churn_inactivity_pipeline, run_clv_modeling

    tt = task_type.lower().strip()
    if tt == "churn_inactivity":
        env = run_churn_inactivity_pipeline(dataset_id, horizon_days=horizon_days, algorithm=algorithm)
        if not env.data.get("supported"):
            raise ValueError(env.data.get("reason") or "Churn pipeline unsupported for this dataset.")
        resolved_algo = env.data.get("algorithm", algorithm)
        reg = register_model_version(
            dataset_id=dataset_id,
            task_type="churn_inactivity",
            algorithm=resolved_algo,
            metrics=env.data["metrics"],
            params={"horizon_days": horizon_days},
            feature_names=[s["feature"] for s in env.data.get("shap_importance", [])],
            limitations="Non-contractual inactivity prediction; temporary inactivity != permanent churn.",
            cutoff_date=env.data.get("cutoff_date"),
            horizon_days=horizon_days,
            promote=promote,
        )
    elif tt == "clv":
        env = run_clv_modeling(dataset_id, horizon_days=horizon_days)
        if not env.data.get("supported"):
            raise ValueError(env.data.get("reason") or "CLV modeling unsupported for this dataset.")
        resolved_algo = "bgnbd_gamma_gamma_gbdt"
        reg = register_model_version(
            dataset_id=dataset_id,
            task_type="clv",
            algorithm=resolved_algo,
            metrics=env.data["metrics"],
            params={"horizon_days": horizon_days},
            feature_names=["recency", "frequency", "monetary", "tenure"],
            limitations="Gross CLV unless COGS/margins are supplied in source dataset.",
            cutoff_date=env.data.get("cutoff_date"),
            horizon_days=horizon_days,
            promote=promote,
        )
    else:
        raise ValueError(f"Unsupported task_type: {task_type}")

    models = list_model_registry(dataset_id)
    champion = next((m for m in models if m.get("task_type") == tt and m.get("is_champion")), None)
    return {
        "registered": reg,
        "dataset_id": dataset_id,
        "task_type": tt,
        "algorithm": resolved_algo,
        "horizon_days": horizon_days,
        "cutoff_date": env.data.get("cutoff_date"),
        "metrics": env.data["metrics"],
        "current_champion": champion,
    }


def compute_feature_drift(dataset_id: str) -> dict[str, Any]:
    """Compare early-half vs recent-half customer feature distributions via PSI and KS two-sample test."""
    pit = build_point_in_time_customer_features(dataset_id, horizon_days=60)
    if not pit.get("supported"):
        return {"supported": False, "features": []}

    df: pd.DataFrame = pit["frame"].sort_values("first_dt")
    mid = len(df) // 2
    if mid < 20:
        return {"supported": False, "features": []}

    ref = df.iloc[:mid]
    cur = df.iloc[mid:]
    out = []
    for col in pit["feature_columns"][:6]:
        r_vals = ref[col].astype(float).values
        c_vals = cur[col].astype(float).values
        ks_stat, ks_p = ks_2samp(r_vals, c_vals)

        # Population Stability Index across 5 reference quantiles
        qs = np.unique(np.percentile(r_vals, [0, 20, 40, 60, 80, 100]))
        psi = 0.0
        if len(qs) >= 3:
            r_hist, _ = np.histogram(r_vals, bins=qs)
            c_hist, _ = np.histogram(c_vals, bins=qs)
            r_pct = np.clip(r_hist / max(len(r_vals), 1), 1e-4, 1.0)
            c_pct = np.clip(c_hist / max(len(c_vals), 1), 1e-4, 1.0)
            psi = float(np.sum((c_pct - r_pct) * np.log(c_pct / r_pct)))

        status = "Significant Drift" if psi >= 0.25 else ("Moderate Shift" if psi >= 0.10 else "Stable")
        out.append({
            "feature": col,
            "ref_mean": round(float(np.mean(r_vals)), 2),
            "cur_mean": round(float(np.mean(c_vals)), 2),
            "psi": round(psi, 4),
            "ks_stat": round(float(ks_stat), 4),
            "ks_p_value": round(float(ks_p), 5),
            "status": status,
        })
    return {"supported": True, "ref_n": int(len(ref)), "cur_n": int(len(cur)), "features": out}


def get_schema_and_profiler(dataset_id: str) -> dict[str, Any]:
    with get_read_conn() as conn:
        tables = fetch_dicts(
            conn,
            """
            SELECT table_name, column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'main'
            ORDER BY table_name, ordinal_position
            """,
        )
        counts = {}
        cur = conn.cursor()
        try:
            for tbl in ["dim_customer", "dim_product", "dim_seller", "dim_location", "fact_orders", "fact_order_items", "fact_payments", "fact_shipments", "fact_reviews", "fact_sessions", "fact_events", "fact_campaigns", "fact_experiments", "fact_inventory"]:
                cnt = cur.execute(f"SELECT COUNT(*) FROM {tbl} WHERE dataset_id = ?", [dataset_id]).fetchone()[0]
                counts[tbl] = int(cnt)
        finally:
            cur.close()

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in tables:
        grouped.setdefault(row["table_name"], []).append({
            "column": row["column_name"],
            "type": row["data_type"],
            "nullable": row["is_nullable"] == "YES",
        })
    return {"dataset_id": dataset_id, "row_counts": counts, "schema": grouped}


def list_and_seed_api_connectors() -> list[dict[str, Any]]:
    settings = get_settings()
    defaults = [
        ("uci_repo", "UCI Machine Learning Repository", "http_archive", "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip", True, "Public CC BY 4.0 empirical archive"),
        ("olist_mirror", "Olist Public GitHub Mirror", "http_csv", "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/olist_orders_dataset.csv", True, "Public CC BY-NC-SA 4.0 Brazilian marketplace"),
        ("criteo_hf", "Criteo Uplift Public Mirror", "http_csv_gz", "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-uplift-v2.1.csv.gz", True, "Public randomized uplift dataset"),
        ("ga4_bigquery", "Google GA4 BigQuery Export", "bigquery", "https://bigquery.googleapis.com", bool(settings.bigquery_project_id), f"Scan limit guard: {settings.bigquery_max_bytes_billed // (1024*1024)} MB dry-run cap"),
        ("shopify_admin", "Shopify Admin REST/GraphQL", "shopify", settings.shopify_store_domain or "Not configured", bool(settings.shopify_admin_token), "Requires explicit store domain + Admin token in .env"),
        ("woocommerce_api", "WooCommerce REST API", "woocommerce", settings.woocommerce_url or "Not configured", bool(settings.woocommerce_key), "Requires consumer key/secret in .env"),
    ]
    with get_write_conn() as conn:
        existing = {r["connector_id"]: r for r in fetch_dicts(conn, "SELECT * FROM api_connectors")}
        for cid, name, ctype, url, auth_ok, notes in defaults:
            if cid not in existing:
                conn.execute(
                    "INSERT INTO api_connectors VALUES (?, ?, ?, ?, ?, 'idle', NULL, NULL, 0, FALSE, ?)",
                    [cid, name, ctype, url, auth_ok, notes],
                )
        rows = fetch_dicts(conn, "SELECT * FROM api_connectors ORDER BY connector_id")
    for r in rows:
        if hasattr(r.get("last_checked_at"), "isoformat"):
            r["last_checked_at"] = r["last_checked_at"].isoformat()
    return rows


def test_api_connector(connector_id: str) -> dict[str, Any]:
    list_and_seed_api_connectors()
    with get_read_conn() as conn:
        rows = fetch_dicts(conn, "SELECT * FROM api_connectors WHERE connector_id = ?", [connector_id])
    if not rows:
        raise ValueError(f"Unknown connector {connector_id}")
    conn_row = rows[0]
    url = conn_row.get("endpoint_url") or ""
    if not url.startswith("http"):
        return {"connector_id": connector_id, "status": "unconfigured", "latency_ms": None, "detail": "Credentials/endpoint not configured in .env"}

    t0 = time.perf_counter()
    status = "healthy"
    detail = "HTTP HEAD reachable"
    fails = int(conn_row.get("consecutive_failures") or 0)
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            resp = client.head(url)
            if resp.status_code >= 400:
                resp = client.get(url, headers={"Range": "bytes=0-64"})
            if resp.status_code >= 400:
                status = "degraded"
                detail = f"HTTP {resp.status_code}"
                fails += 1
            else:
                fails = 0
                detail = f"HTTP {resp.status_code}"
    except Exception as exc:
        status = "unreachable"
        detail = str(exc)
        fails += 1

    latency_ms = int((time.perf_counter() - t0) * 1000)
    circuit_open = fails >= 3
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with get_write_conn() as conn:
        conn.execute(
            """
            UPDATE api_connectors
            SET status = ?, last_checked_at = ?, last_latency_ms = ?, consecutive_failures = ?, circuit_open = ?
            WHERE connector_id = ?
            """,
            [status, now, latency_ms, fails, circuit_open, connector_id],
        )
    return {
        "connector_id": connector_id,
        "status": status,
        "latency_ms": latency_ms,
        "circuit_open": circuit_open,
        "detail": detail,
    }


def get_model_performance_and_ood(dataset_id: str) -> dict[str, Any]:
    """Combine model registry, feature drift, and 99th-percentile out-of-distribution tail checks."""
    registry = list_model_registry(dataset_id)
    drift = compute_feature_drift(dataset_id)
    ood = {"supported": False, "tail_customers": 0, "share_pct": 0.0, "max_spend_p99": None}
    pit = build_point_in_time_customer_features(dataset_id, horizon_days=60)
    if pit.get("supported") and not pit["frame"].empty:
        df = pit["frame"]
        p99_spend = float(np.percentile(df["hist_spend"].astype(float).values, 99))
        p99_ord = float(np.percentile(df["hist_orders"].astype(float).values, 99))
        tail = int(((df["hist_spend"] > p99_spend) | (df["hist_orders"] > p99_ord)).sum())
        ood = {
            "supported": True,
            "total_entities": int(len(df)),
            "tail_customers": tail,
            "share_pct": round((tail / max(len(df), 1)) * 100.0, 2),
            "spend_p99_threshold": round(p99_spend, 2),
            "orders_p99_threshold": round(p99_ord, 1),
        }
    return {"dataset_id": dataset_id, "registry": registry, "drift": drift, "ood": ood}


def get_system_status_and_alerts(dataset_id: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    db_path = settings.rona_duckdb_path
    db_size_mb = round(db_path.stat().st_size / (1024 * 1024), 2) if db_path.exists() else 0.0
    with get_read_conn() as conn:
        datasets = fetch_dicts(conn, "SELECT dataset_id, name, provenance_mode, status, supports_events, supports_uplift, supports_reviews, supports_delivery, supports_inventory FROM dim_dataset")
        cur = conn.cursor()
        try:
            total_orders = int(cur.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0])
            total_items = int(cur.execute("SELECT COUNT(*) FROM fact_order_items").fetchone()[0])
            total_customers = int(cur.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0])
        finally:
            cur.close()

    alerts: list[dict[str, str]] = []
    if dataset_id:
        with get_read_conn() as conn:
            cur = conn.cursor()
            try:
                inv_low = int(cur.execute("SELECT COUNT(*) FROM fact_inventory WHERE dataset_id = ? AND (on_hand_qty - reserved_qty) <= reorder_point", [dataset_id]).fetchone()[0])
                late_rate = cur.execute("SELECT AVG(CASE WHEN is_late THEN 1.0 ELSE 0.0 END) FROM fact_shipments WHERE dataset_id = ? AND is_late IS NOT NULL", [dataset_id]).fetchone()[0]
                cancel_rate = cur.execute("SELECT AVG(CASE WHEN is_cancelled THEN 1.0 ELSE 0.0 END) FROM fact_orders WHERE dataset_id = ?", [dataset_id]).fetchone()[0]
            finally:
                cur.close()
        if inv_low > 0:
            alerts.append({"severity": "warning", "module": "Inventory", "message": f"{inv_low} SKUs are at or below reorder point in {dataset_id}."})
        if late_rate is not None and float(late_rate) > 0.05:
            alerts.append({"severity": "info", "module": "Delivery", "message": f"Observed late-delivery rate is {float(late_rate)*100:.1f}% in {dataset_id}."})
        if cancel_rate is not None and float(cancel_rate) > 0.10:
            alerts.append({"severity": "warning", "module": "Orders", "message": f"Order/invoice cancellation ratio is {float(cancel_rate)*100:.1f}% in {dataset_id}."})

    return {
        "duckdb_size_mb": db_size_mb,
        "totals": {"orders": total_orders, "order_items": total_items, "customers": total_customers, "datasets": len(datasets)},
        "feature_flags": {
            "uci_retail_ii": any(d["dataset_id"] == "uci_retail_ii" and d["status"] == "ready" for d in datasets),
            "olist_brazil": any(d["dataset_id"] == "olist_brazil" and d["status"] == "ready" for d in datasets),
            "criteo_uplift": any(d["dataset_id"] == "criteo_uplift" and d["status"] == "ready" for d in datasets),
            "ga4_bigquery": bool(settings.bigquery_project_id),
            "shopify_live": bool(settings.shopify_admin_token),
            "synthetic_studio": any(d["dataset_id"] == "synthetic_commerce" and d["status"] == "ready" for d in datasets),
        },
        "alerts": alerts,
    }
