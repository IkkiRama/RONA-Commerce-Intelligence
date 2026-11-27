from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from app.schemas import ProvenanceEnvelope
from app.services.provenance import build_envelope
from app.warehouse.db import fetch_dicts, get_dataset_meta, get_read_conn


def run_demand_forecasting(dataset_id: str, horizon_days: int = 28) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT CAST(ordered_at AS DATE) AS dt, SUM(item_count) AS units, SUM(net_merchandise_value) AS sales
            FROM fact_orders
            WHERE dataset_id = ? AND NOT is_cancelled
            GROUP BY 1
            ORDER BY 1
            """,
            [dataset_id],
        )
    df = pd.DataFrame(rows)
    if len(df) < 35:
        return build_envelope(dataset_id, analytical_grain="daily_demand", sample_size=len(df), methodology_note="Need >= 35 daily points for rolling forecast validation.", data={"supported": False, "benchmarks": [], "series": []})

    df["dt"] = pd.to_datetime(df["dt"])
    idx = pd.date_range(df["dt"].min(), df["dt"].max(), freq="D")
    daily = df.set_index("dt")["units"].reindex(idx, fill_value=0.0).astype(float)

    h = min(max(horizon_days, 7), max(7, len(daily) // 4))
    train = daily.iloc[:-h]
    test = daily.iloc[-h:]

    # 1. Naive & Seasonal Naive (7d)
    naive_pred = np.full(h, float(train.iloc[-1]))
    s_tail = train.iloc[-7:].values
    snaive_pred = np.resize(s_tail, h)

    # 2. Holt-Winters Exponential Smoothing
    try:
        ets_fit = ExponentialSmoothing(train, trend="add", seasonal="add", seasonal_periods=7, initialization_method="estimated").fit()
        ets_pred = np.maximum(ets_fit.forecast(h).values, 0.0)
    except Exception:
        ets_pred = naive_pred.copy()

    # 3. Croston-SBA intermittent estimator
    def _croston_sba(series: np.ndarray, alpha: float = 0.15) -> float:
        nz = np.where(series > 0)[0]
        if len(nz) == 0:
            return 0.0
        q_hat = float(series[nz[0]])
        p_hat = float(nz[0] + 1)
        prev = nz[0]
        for i in nz[1:]:
            q_hat = alpha * series[i] + (1 - alpha) * q_hat
            p_hat = alpha * (i - prev) + (1 - alpha) * p_hat
            prev = i
        return (1.0 - alpha / 2.0) * (q_hat / max(p_hat, 1.0))

    croston_val = _croston_sba(train.values)
    croston_pred = np.full(h, croston_val)

    # 4. LightGBM lag features recursive forecast
    lag_df = pd.DataFrame({"y": daily.values})
    for lag in [1, 2, 3, 7, 14]:
        lag_df[f"lag_{lag}"] = lag_df["y"].shift(lag)
    lag_df["dow"] = idx.dayofweek
    lag_df["roll_7"] = lag_df["y"].shift(1).rolling(7).mean()
    train_lag = lag_df.iloc[14:-h].dropna()
    lgb_pred = naive_pred.copy()
    if len(train_lag) >= 20:
        fcols = [c for c in train_lag.columns if c != "y"]
        mod = lgb.LGBMRegressor(n_estimators=80, max_depth=4, learning_rate=0.08, random_state=42, verbose=-1)
        mod.fit(train_lag[fcols], train_lag["y"])
        hist_buf = list(train.values)
        preds = []
        for step_i in range(h):
            cur_dt = test.index[step_i]
            row_feat = {
                "lag_1": hist_buf[-1],
                "lag_2": hist_buf[-2],
                "lag_3": hist_buf[-3],
                "lag_7": hist_buf[-7],
                "lag_14": hist_buf[-14],
                "dow": cur_dt.dayofweek,
                "roll_7": float(np.mean(hist_buf[-7:])),
            }
            p_val = max(0.0, float(mod.predict(pd.DataFrame([row_feat]))[0]))
            preds.append(p_val)
            hist_buf.append(p_val)
        lgb_pred = np.array(preds)

    # Metrics (MAE, WAPE, MASE vs seasonal naive in-sample diff)
    scale_denom = float(np.mean(np.abs(train.values[7:] - train.values[:-7]))) or 1.0
    actual_sum = float(np.sum(test.values)) or 1.0

    def _eval(pred: np.ndarray, name: str) -> dict[str, Any]:
        mae = float(mean_absolute_error(test.values, pred))
        wape = float(np.sum(np.abs(test.values - pred)) / actual_sum * 100.0)
        mase = mae / scale_denom
        return {"model": name, "mae": round(mae, 2), "wape_pct": round(wape, 2), "mase": round(mase, 3)}

    benchmarks = [
        _eval(naive_pred, "Naive Baseline"),
        _eval(snaive_pred, "Seasonal Naive (7d)"),
        _eval(ets_pred, "Holt-Winters ETS"),
        _eval(lgb_pred, "LightGBM Lags"),
        _eval(croston_pred, "Croston-SBA (Intermittent)"),
    ]
    best_pred = ets_pred if benchmarks[2]["mae"] <= benchmarks[3]["mae"] else lgb_pred
    resid_std = float(np.std(test.values - best_pred)) or 1.0

    history_tail = [
        {"date": str(d.date()), "actual": round(float(v), 1), "forecast": None, "lower_95": None, "upper_95": None}
        for d, v in train.iloc[-35:].items()
    ]
    holdout_pts = [
        {
            "date": str(d.date()),
            "actual": round(float(act), 1),
            "forecast": round(float(fc), 1),
            "lower_95": round(max(0.0, float(fc - 1.96 * resid_std)), 1),
            "upper_95": round(float(fc + 1.96 * resid_std), 1),
        }
        for d, act, fc in zip(test.index, test.values, best_pred)
    ]

    return build_envelope(
        dataset_id,
        analytical_grain="daily_demand_units",
        sample_size=len(daily),
        methodology_note=f"Rolling out-of-sample holdout over last {h} days comparing Naive, Seasonal Naive, Holt-Winters ETS, LightGBM, and Croston-SBA.",
        data={"supported": True, "horizon_days": h, "benchmarks": sorted(benchmarks, key=lambda b: b["mae"]), "series": history_tail + holdout_pts},
    )


def get_inventory_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    with get_read_conn() as conn:
        inv = fetch_dicts(
            conn,
            """
            SELECT
                inv.product_key,
                p.product_name,
                p.category_name,
                inv.on_hand_qty,
                inv.reserved_qty,
                inv.reorder_point,
                inv.safety_stock,
                inv.lead_time_days,
                inv.unit_cost
            FROM fact_inventory inv
            LEFT JOIN dim_product p ON p.dataset_id = inv.dataset_id AND p.product_key = inv.product_key
            WHERE inv.dataset_id = ?
            ORDER BY inv.on_hand_qty ASC
            """,
            [dataset_id],
        )
        vel = fetch_dicts(
            conn,
            """
            SELECT i.product_key, SUM(i.quantity) / GREATEST(DATE_DIFF('day', MIN(CAST(o.ordered_at AS DATE)), MAX(CAST(o.ordered_at AS DATE))), 1.0) AS daily_units
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled
            GROUP BY 1
            """,
            [dataset_id],
        )
    vel_map = {r["product_key"]: float(r["daily_units"] or 0.1) for r in vel}

    if not inv:
        return build_envelope(
            dataset_id,
            analytical_grain="sku_snapshot",
            sample_size=0,
            methodology_note="Empirical stock-on-hand ledger is unavailable in this public transaction dataset.",
            warnings=["Switch to Synthetic Commerce Studio for full warehouse inventory, safety stock, and stockout risk modeling."],
            override_provenance="unavailable",
            data={"supported": False, "items": []},
        )

    items = []
    at_risk = 0
    for row in inv:
        d_units = max(vel_map.get(row["product_key"], 0.2), 0.05)
        avail = max(0, int(row["on_hand_qty"]) - int(row["reserved_qty"]))
        days_cover = round(avail / d_units, 1)
        below_rop = avail <= int(row["reorder_point"])
        if below_rop:
            at_risk += 1
        items.append({
            **row,
            "available_qty": avail,
            "daily_demand_est": round(d_units, 2),
            "days_of_supply": days_cover,
            "stockout_risk": "High (Below ROP)" if below_rop else ("Watch" if days_cover < row["lead_time_days"] * 1.5 else "Healthy"),
            "inventory_value": round(avail * float(row["unit_cost"]), 2),
        })

    return build_envelope(
        dataset_id,
        analytical_grain="sku_inventory_snapshot",
        sample_size=len(items),
        methodology_note="Days of supply = available_qty / empirical daily unit velocity; stockout risk flagged when available_qty <= reorder_point.",
        data={"supported": True, "at_risk_skus": at_risk, "total_skus": len(items), "items": items},
    )


def get_delivery_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    if not meta or not meta.get("supports_delivery"):
        return build_envelope(
            dataset_id,
            analytical_grain="order_shipment",
            sample_size=0,
            methodology_note="Carrier & delivery timestamps are not present in this dataset.",
            warnings=["Switch to Olist Brazilian E-Commerce or Synthetic Commerce Studio for delivery & late-risk modeling."],
            override_provenance="unavailable",
            data={"supported": False, "corridors": [], "model_metrics": None},
        )

    with get_read_conn() as conn:
        corridors = fetch_dicts(
            conn,
            """
            SELECT
                COALESCE(origin_state, 'Unknown') AS origin_state,
                COALESCE(dest_state, 'Unknown') AS dest_state,
                COUNT(*) AS shipments,
                AVG(total_delivery_days) AS avg_days,
                AVG(CASE WHEN is_late THEN 1.0 ELSE 0.0 END) * 100.0 AS late_rate_pct,
                AVG(freight_value) AS avg_freight
            FROM fact_shipments
            WHERE dataset_id = ? AND total_delivery_days IS NOT NULL
            GROUP BY 1, 2
            HAVING COUNT(*) >= 10
            ORDER BY shipments DESC
            LIMIT 25
            """,
            [dataset_id],
        )
        # Checkout-time ONLY features for late delivery risk classifier (no post-dispatch timestamps!)
        ship_ml = fetch_dicts(
            conn,
            """
            SELECT
                s.is_late,
                s.freight_value,
                o.net_merchandise_value,
                o.item_count,
                DATE_DIFF('day', o.ordered_at, o.estimated_delivery_at) AS promised_window_days,
                CASE WHEN s.origin_state = s.dest_state THEN 1 ELSE 0 END AS same_state
            FROM fact_shipments s
            JOIN fact_orders o ON o.dataset_id = s.dataset_id AND o.order_id = s.order_id
            WHERE s.dataset_id = ?
              AND s.is_late IS NOT NULL
              AND o.estimated_delivery_at IS NOT NULL
            LIMIT 25000
            """,
            [dataset_id],
        )

    model_metrics = None
    if len(ship_ml) >= 100:
        sdf = pd.DataFrame(ship_ml).dropna()
        y = sdf["is_late"].astype(int).values
        if len(np.unique(y)) == 2:
            fcols = ["freight_value", "net_merchandise_value", "item_count", "promised_window_days", "same_state"]
            X = sdf[fcols].astype(float).values
            X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
            clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=400, class_weight="balanced"))
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_te)[:, 1]
            model_metrics = {
                "algorithm": "Checkout-Time Logistic Classifier",
                "sample_size": int(len(sdf)),
                "observed_late_rate_pct": round(float(np.mean(y) * 100.0), 2),
                "roc_auc": round(float(roc_auc_score(y_te, probs)), 4),
                "features_used": fcols,
                "leakage_guard": "Excludes carrier handoff and post-dispatch timestamps.",
            }

    for c in corridors:
        c["avg_days"] = round(float(c["avg_days"] or 0.0), 2)
        c["late_rate_pct"] = round(float(c["late_rate_pct"] or 0.0), 2)
        c["avg_freight"] = round(float(c["avg_freight"] or 0.0), 2)

    return build_envelope(
        dataset_id,
        analytical_grain="order_shipment",
        sample_size=sum(int(c["shipments"]) for c in corridors),
        methodology_note="Late-delivery risk model uses exclusively checkout-time features (freight, order value, item count, promised window, intra-state flag).",
        data={"supported": True, "corridors": corridors, "model_metrics": model_metrics},
    )


def get_seller_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            WITH seller_sales AS (
                SELECT
                    i.seller_key,
                    COUNT(DISTINCT i.order_id) AS orders,
                    SUM(i.gross_amount) AS gmv,
                    SUM(CASE WHEN i.is_cancelled THEN 1 ELSE 0 END) AS cancelled_lines
                FROM fact_order_items i
                WHERE i.dataset_id = ? AND i.seller_key IS NOT NULL
                GROUP BY 1
            ),
            seller_rev AS (
                SELECT seller_key, COUNT(*) AS reviews, AVG(rating) AS avg_rating
                FROM fact_reviews
                WHERE dataset_id = ? AND seller_key IS NOT NULL
                GROUP BY 1
            ),
            seller_ship AS (
                SELECT seller_key, AVG(CASE WHEN is_late = FALSE THEN 1.0 ELSE 0.0 END) * 100.0 AS punctuality_pct
                FROM fact_shipments
                WHERE dataset_id = ? AND seller_key IS NOT NULL AND is_late IS NOT NULL
                GROUP BY 1
            )
            SELECT
                s.seller_key,
                s.seller_pseudo_name,
                s.city,
                s.state,
                ss.orders,
                ss.gmv,
                ss.cancelled_lines,
                COALESCE(sr.reviews, 0) AS reviews,
                sr.avg_rating,
                sh.punctuality_pct
            FROM dim_seller s
            JOIN seller_sales ss ON ss.seller_key = s.seller_key
            LEFT JOIN seller_rev sr ON sr.seller_key = s.seller_key
            LEFT JOIN seller_ship sh ON sh.seller_key = s.seller_key
            WHERE s.dataset_id = ?
            ORDER BY ss.gmv DESC
            LIMIT 40
            """,
            [dataset_id, dataset_id, dataset_id, dataset_id],
        )
    if not rows:
        return build_envelope(dataset_id, analytical_grain="seller", sample_size=0, methodology_note="Single-merchant dataset without marketplace seller breakdown.", override_provenance="unavailable", data={"supported": False, "sellers": []})

    global_mean = float(np.mean([r["avg_rating"] for r in rows if r["avg_rating"] is not None]) if any(r["avg_rating"] is not None for r in rows) else 4.0)
    m_prior = 10.0
    for r in rows:
        n_rev = int(r["reviews"] or 0)
        raw_r = float(r["avg_rating"]) if r["avg_rating"] is not None else global_mean
        # Empirical Bayes shrinkage score accounts for low sample sizes
        r["bayes_rating"] = round((n_rev * raw_r + m_prior * global_mean) / (n_rev + m_prior), 2)
        r["avg_rating"] = round(float(r["avg_rating"]), 2) if r["avg_rating"] is not None else None
        r["punctuality_pct"] = round(float(r["punctuality_pct"]), 1) if r["punctuality_pct"] is not None else None
        r["gmv"] = round(float(r["gmv"] or 0.0), 2)

    return build_envelope(
        dataset_id,
        analytical_grain="pseudonymous_seller",
        sample_size=len(rows),
        methodology_note="Rankings pair raw review scores with Empirical Bayes shrinkage (m=10 prior) to avoid over-interpreting sellers with tiny sample sizes.",
        data={"supported": True, "sellers": rows},
    )


def get_geographic_analytics(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT
                COALESCE(l.state, l.country, 'Unknown') AS state_or_country,
                MAX(l.country) AS country,
                MAX(l.region) AS region,
                AVG(l.lat) AS lat,
                AVG(l.lon) AS lon,
                COUNT(DISTINCT o.order_id) AS orders,
                COUNT(DISTINCT CASE WHEN NOT o.is_anonymous_customer THEN o.customer_key ELSE NULL END) AS customers,
                SUM(o.net_merchandise_value) AS net_sales,
                AVG(o.net_merchandise_value) AS aov
            FROM fact_orders o
            LEFT JOIN dim_location l ON l.dataset_id = o.dataset_id AND l.location_key = o.location_key
            WHERE o.dataset_id = ? AND NOT o.is_cancelled
            GROUP BY 1
            ORDER BY net_sales DESC
            """,
            [dataset_id],
        )
    for r in rows:
        r["net_sales"] = round(float(r["net_sales"] or 0.0), 2)
        r["aov"] = round(float(r["aov"] or 0.0), 2)
        r["lat"] = round(float(r["lat"]), 4) if r["lat"] is not None else None
        r["lon"] = round(float(r["lon"]), 4) if r["lon"] is not None else None

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                "properties": {k: v for k, v in r.items() if k not in ("lat", "lon")},
            }
            for r in rows
            if r["lat"] is not None and r["lon"] is not None
        ],
    }
    return build_envelope(
        dataset_id,
        analytical_grain="state_or_country_aggregate",
        sample_size=len(rows),
        methodology_note="Geographic metrics are aggregated to state/country centroids to preserve buyer address privacy.",
        data={"regions": rows, "geojson": geojson},
    )


def get_payments_and_pricing_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        payments = fetch_dicts(
            conn,
            """
            SELECT
                payment_type,
                COUNT(*) AS tx_count,
                SUM(payment_value) AS total_value,
                AVG(payment_value) AS avg_value,
                AVG(installments) AS avg_installments,
                MAX(installments) AS max_installments
            FROM fact_payments
            WHERE dataset_id = ?
            GROUP BY 1
            ORDER BY total_value DESC
            """,
            [dataset_id],
        )
        sku_prices = fetch_dicts(
            conn,
            """
            SELECT
                COALESCE(p.category_name, 'General') AS category,
                i.unit_price,
                SUM(i.quantity) AS units
            FROM fact_order_items i
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND i.unit_price > 0
            GROUP BY 1, 2
            LIMIT 5000
            """,
            [dataset_id],
        )

    for p in payments:
        p["total_value"] = round(float(p["total_value"] or 0.0), 2)
        p["avg_value"] = round(float(p["avg_value"] or 0.0), 2)
        p["avg_installments"] = round(float(p["avg_installments"] or 1.0), 2)

    elasticity = None
    pdf = pd.DataFrame(sku_prices)
    if len(pdf) >= 30:
        log_p = np.log(pdf["unit_price"].astype(float).values)
        log_q = np.log(np.maximum(pdf["units"].astype(float).values, 1.0))
        slope, intercept = np.polyfit(log_p, log_q, 1)
        elasticity = {
            "observational_log_log_slope": round(float(slope), 3),
            "median_price": round(float(pdf["unit_price"].median()), 2),
            "p90_price": round(float(np.percentile(pdf["unit_price"], 90)), 2),
            "caveat": "Observational cross-SKU log-log slope reflects association across price tiers, NOT causal price elasticity (requires randomized price experiments or IV identification).",
        }

    return build_envelope(
        dataset_id,
        analytical_grain="payment_and_price_point",
        sample_size=len(payments) + len(pdf),
        methodology_note="Payment mix aggregated at payment sequence grain; observational pricing summarizes cross-sectional price distribution with causal caveats.",
        data={"payments": payments, "pricing": elasticity},
    )


def detect_transaction_anomalies(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT
                o.order_id,
                COALESCE(c.pseudo_id, o.customer_key, 'ANON') AS pseudo_id,
                CAST(o.ordered_at AS DATE) AS order_date,
                o.item_count,
                o.distinct_sku_count,
                o.net_merchandise_value,
                o.freight_amount,
                o.is_cancelled
            FROM fact_orders o
            LEFT JOIN dim_customer c ON c.dataset_id = o.dataset_id AND c.customer_key = o.customer_key
            WHERE o.dataset_id = ? AND NOT o.is_cancelled AND o.net_merchandise_value > 0
            ORDER BY o.ordered_at DESC
            LIMIT 15000
            """,
            [dataset_id],
        )
    df = pd.DataFrame(rows)
    if len(df) < 30:
        return build_envelope(dataset_id, analytical_grain="order", sample_size=len(df), methodology_note="Insufficient orders for anomaly scoring.", data={"summary": {}, "queue": []})

    feats = df[["item_count", "distinct_sku_count", "net_merchandise_value", "freight_amount"]].astype(float).values
    X = StandardScaler().fit_transform(np.log1p(np.maximum(feats, 0.0)))

    # 1. Robust MAD Z-score on order value
    vals = df["net_merchandise_value"].astype(float).values
    med = float(np.median(vals))
    mad = float(np.median(np.abs(vals - med))) or 1.0
    df["mad_z"] = np.round(0.6745 * (vals - med) / mad, 2)

    # 2. Isolation Forest + LOF consensus
    iso = IsolationForest(contamination=0.02, random_state=42)
    iso_flag = iso.fit_predict(X) == -1
    iso_score = -iso.score_samples(X)

    lof = LocalOutlierFactor(n_neighbors=min(20, len(df) - 1), contamination=0.02)
    lof_flag = lof.fit_predict(X) == -1

    df["iso_flag"] = iso_flag
    df["lof_flag"] = lof_flag
    df["anomaly_score"] = np.round(iso_score, 4)
    df["rule_flag"] = (df["mad_z"].abs() >= 5.0) | (df["freight_amount"] > df["net_merchandise_value"] * 1.5)
    df["signals"] = df["iso_flag"].astype(int) + df["lof_flag"].astype(int) + df["rule_flag"].astype(int)
    df["order_date"] = df["order_date"].astype(str)

    flagged = df[df["signals"] >= 1].sort_values(["signals", "anomaly_score"], ascending=False).head(30)
    queue = flagged[["order_id", "pseudo_id", "order_date", "item_count", "net_merchandise_value", "freight_amount", "mad_z", "signals", "anomaly_score"]].round(2).to_dict("records")

    return build_envelope(
        dataset_id,
        analytical_grain="order",
        sample_size=len(df),
        methodology_note="Consensus outlier screening combining Robust MAD Z-score, Isolation Forest, and Local Outlier Factor. Flagged orders require human review — never treated as confirmed fraud without verified labels.",
        warnings=["Unusual order amounts or freight ratios are statistical outliers for analyst review, not fraud verdicts."],
        data={
            "summary": {
                "scanned_orders": int(len(df)),
                "isolation_forest_flagged": int(iso_flag.sum()),
                "lof_flagged": int(lof_flag.sum()),
                "multi_signal_consensus": int((df["signals"] >= 2).sum()),
            },
            "queue": queue,
        },
    )


def get_pricing_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    """Category price distributions, historical SKU price dispersion, and observational slope with causal warning."""
    with get_read_conn() as conn:
        cat_rows = fetch_dicts(
            conn,
            """
            SELECT
                COALESCE(p.category_name, 'General') AS category,
                COUNT(DISTINCT i.product_key) AS skus,
                SUM(i.quantity) AS units_sold,
                ROUND(QUANTILE_CONT(i.unit_price, 0.10), 2) AS p10_price,
                ROUND(MEDIAN(i.unit_price), 2) AS median_price,
                ROUND(QUANTILE_CONT(i.unit_price, 0.90), 2) AS p90_price,
                ROUND(AVG(i.unit_price), 2) AS mean_price
            FROM fact_order_items i
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND i.unit_price > 0
            GROUP BY 1
            ORDER BY units_sold DESC
            LIMIT 20
            """,
            [dataset_id],
        )
        sku_disp = fetch_dicts(
            conn,
            """
            SELECT
                i.product_key,
                COALESCE(p.product_name, i.product_key) AS product_name,
                COALESCE(p.category_name, 'General') AS category_name,
                COUNT(*) AS lines,
                ROUND(MIN(i.unit_price), 2) AS min_price,
                ROUND(MEDIAN(i.unit_price), 2) AS median_price,
                ROUND(MAX(i.unit_price), 2) AS max_price,
                ROUND(STDDEV_POP(i.unit_price), 2) AS std_price,
                SUM(i.quantity) AS total_units
            FROM fact_order_items i
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND i.unit_price > 0
            GROUP BY 1, 2, 3
            HAVING COUNT(*) >= 10
            ORDER BY std_price DESC, total_units DESC
            LIMIT 25
            """,
            [dataset_id],
        )

    pdf = pd.DataFrame(sku_disp)
    obs_slope = None
    if len(pdf) >= 8:
        log_p = np.log(np.maximum(pdf["median_price"].astype(float).values, 1e-4))
        log_q = np.log(np.maximum(pdf["total_units"].astype(float).values, 1.0))
        if np.std(log_p) > 1e-6:
            obs_slope = round(float(np.polyfit(log_p, log_q, 1)[0]), 3)

    return build_envelope(
        dataset_id,
        analytical_grain="category_and_sku_price",
        sample_size=len(cat_rows) + len(sku_disp),
        methodology_note="Summarizes empirical price tiers (P10/Median/P90) and historical unit-price variation across transactions.",
        warnings=[
            "Observational log-log price-volume slopes capture cross-SKU positioning and promotional selection bias, NOT causal price elasticity. Use randomized price tests before setting automated repricing."
        ],
        data={
            "observational_log_log_slope": obs_slope,
            "category_tiers": cat_rows,
            "sku_price_dispersion": sku_disp,
        },
    )
