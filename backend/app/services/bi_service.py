from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

from app.services.provenance import build_envelope
from app.schemas import ProvenanceEnvelope
from app.warehouse.db import fetch_dicts, get_dataset_meta, get_read_conn


def _dataset_warnings(meta: dict[str, Any] | None) -> list[str]:
    warnings: list[str] = []
    if not meta:
        return warnings
    if not meta.get("supports_margins"):
        warnings.append("Platform revenue, COGS, and contribution margin are unavailable in this empirical source (GMV != revenue).")
    if meta.get("dataset_id") == "uci_retail_ii":
        warnings.append("Anonymous guest checkouts are included in GMV/order totals and excluded from customer-grain repeat/retention denominators.")
    if meta.get("dataset_id") == "olist_brazil":
        warnings.append("Olist orders are deduplicated via customer_unique_id; empirical repeat-purchase rate is ~3%.")
    return warnings


def get_bi_overview(
    dataset_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    date_filter = ""
    params: list[Any] = [dataset_id]
    if start_date:
        date_filter += " AND CAST(ordered_at AS DATE) >= CAST(? AS DATE)"
        params.append(start_date)
    if end_date:
        date_filter += " AND CAST(ordered_at AS DATE) <= CAST(? AS DATE)"
        params.append(end_date)

    with get_read_conn() as conn:
        kpi_rows = fetch_dicts(
            conn,
            f"""
            SELECT
                COUNT(*) AS total_orders,
                SUM(CASE WHEN NOT is_cancelled THEN 1 ELSE 0 END) AS valid_orders,
                SUM(CASE WHEN is_cancelled THEN 1 ELSE 0 END) AS cancelled_orders,
                SUM(CASE WHEN is_returned THEN 1 ELSE 0 END) AS returned_orders,
                COALESCE(SUM(CASE WHEN NOT is_cancelled THEN items_gross_amount + freight_amount ELSE 0 END), 0) AS gmv,
                COALESCE(SUM(CASE WHEN NOT is_cancelled THEN net_merchandise_value ELSE 0 END), 0) AS net_merchandise_value,
                SUM(CASE WHEN NOT is_cancelled THEN platform_revenue_amount ELSE NULL END) AS platform_revenue,
                SUM(CASE WHEN NOT is_cancelled THEN contribution_margin_amount ELSE NULL END) AS contribution_margin,
                COUNT(DISTINCT CASE WHEN NOT is_cancelled AND NOT is_anonymous_customer THEN customer_key ELSE NULL END) AS active_identified_customers,
                SUM(CASE WHEN is_anonymous_customer THEN 1 ELSE 0 END) AS anonymous_orders
            FROM fact_orders
            WHERE dataset_id = ? {date_filter}
            """,
            params,
        )
        kpi = kpi_rows[0] if kpi_rows else {}

        cust_repeat = fetch_dicts(
            conn,
            f"""
            WITH cust_orders AS (
                SELECT
                    customer_key,
                    COUNT(*) AS order_cnt,
                    MIN(CAST(ordered_at AS DATE)) AS min_ord_dt,
                    MAX(CAST(ordered_at AS DATE)) AS max_ord_dt
                FROM fact_orders
                WHERE dataset_id = ? AND NOT is_cancelled AND NOT is_anonymous_customer AND customer_key IS NOT NULL
                {date_filter}
                GROUP BY customer_key
            ),
            bounds AS (
                SELECT MAX(CAST(ordered_at AS DATE)) AS max_ref
                FROM fact_orders
                WHERE dataset_id = ? AND NOT is_cancelled {date_filter}
            )
            SELECT
                COUNT(*) AS total_buyers,
                SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
                SUM(CASE WHEN order_cnt = 1 THEN 1 ELSE 0 END) AS one_time_buyers,
                SUM(CASE WHEN DATE_DIFF('day', max_ord_dt, bounds.max_ref) > 90 THEN 1 ELSE 0 END) AS inactive_90d_buyers
            FROM cust_orders CROSS JOIN bounds
            """,
            params + params,
        )
        cr = cust_repeat[0] if cust_repeat else {}

        deliv_rows = fetch_dicts(
            conn,
            f"""
            SELECT
                COUNT(*) AS shipped_orders,
                AVG(s.total_delivery_days) AS avg_delivery_days,
                AVG(CASE WHEN s.is_late = FALSE THEN 1.0 WHEN s.is_late = TRUE THEN 0.0 ELSE NULL END) AS punctuality_rate
            FROM fact_shipments s
            JOIN fact_orders o ON o.dataset_id = s.dataset_id AND o.order_id = s.order_id
            WHERE s.dataset_id = ? AND NOT o.is_cancelled {date_filter.replace('ordered_at', 'o.ordered_at')}
            """,
            params,
        )
        dr = deliv_rows[0] if deliv_rows else {}

        rev_rows = fetch_dicts(
            conn,
            f"""
            SELECT
                COUNT(*) AS review_count,
                AVG(r.rating) AS avg_rating
            FROM fact_reviews r
            WHERE r.dataset_id = ?
            """,
            [dataset_id],
        )
        rr = rev_rows[0] if rev_rows else {}

        monthly_series = fetch_dicts(
            conn,
            f"""
            SELECT
                STRFTIME(DATE_TRUNC('month', ordered_at), '%Y-%m') AS period,
                COUNT(*) AS orders,
                SUM(CASE WHEN NOT is_cancelled THEN items_gross_amount + freight_amount ELSE 0 END) AS gmv,
                SUM(CASE WHEN NOT is_cancelled THEN net_merchandise_value ELSE 0 END) AS net_merchandise_value,
                COUNT(DISTINCT CASE WHEN NOT is_cancelled AND NOT is_anonymous_customer THEN customer_key ELSE NULL END) AS active_customers,
                SUM(CASE WHEN NOT is_cancelled THEN platform_revenue_amount ELSE NULL END) AS platform_revenue
            FROM fact_orders
            WHERE dataset_id = ? {date_filter}
            GROUP BY 1
            ORDER BY 1
            """,
            params,
        )

        cat_rows = fetch_dicts(
            conn,
            f"""
            SELECT
                COALESCE(p.category_name, 'Uncategorized') AS category,
                COUNT(DISTINCT i.order_id) AS orders,
                SUM(i.quantity) AS units,
                SUM(i.gross_amount) AS merchandise_value
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled {date_filter.replace('ordered_at', 'o.ordered_at')}
            GROUP BY 1
            ORDER BY merchandise_value DESC
            LIMIT 12
            """,
            params,
        )

        camp_rows = fetch_dicts(
            conn,
            """
            SELECT COALESCE(SUM(spend), 0) AS spend, COALESCE(SUM(attributed_gmv), 0) AS attr_gmv, COALESCE(SUM(attributed_orders), 0) AS attr_orders
            FROM fact_campaigns WHERE dataset_id = ?
            """,
            [dataset_id],
        )
        camp = camp_rows[0] if camp_rows else {}

    valid_orders = int(kpi.get("valid_orders") or 0)
    total_orders = int(kpi.get("total_orders") or 0)
    gmv = float(kpi.get("gmv") or 0.0)
    nmv = float(kpi.get("net_merchandise_value") or 0.0)
    aov = round(gmv / valid_orders, 2) if valid_orders else 0.0
    total_buyers = int(cr.get("total_buyers") or 0)
    repeat_buyers = int(cr.get("repeat_buyers") or 0)
    inactive_90 = int(cr.get("inactive_90d_buyers") or 0)

    # Period-over-period delta on last two full months
    gmv_mom_pct = None
    if len(monthly_series) >= 2 and float(monthly_series[-2]["gmv"] or 0) > 0:
        prev = float(monthly_series[-2]["gmv"])
        curr = float(monthly_series[-1]["gmv"])
        gmv_mom_pct = round(((curr - prev) / prev) * 100.0, 2)

    spend = float(camp.get("spend") or 0.0)
    attr_gmv = float(camp.get("attr_gmv") or 0.0)
    roas = round(attr_gmv / spend, 2) if spend > 0 else None
    cac = round(spend / max(int(camp.get("attr_orders") or 0), 1), 2) if spend > 0 else None

    # Deterministic rule-based Automated Business Briefing
    briefing_points = [
        f"Analyzed {valid_orders:,} valid orders totaling {gmv:,.2f} GMV ({nmv:,.2f} net merchandise value) with AOV {aov:,.2f}.",
        f"Repeat purchase rate across {total_buyers:,} identified buyers is {round((repeat_buyers / total_buyers) * 100, 2) if total_buyers else 0.0}% ({inactive_90:,} inactive > 90 days from period end).",
    ]
    if cat_rows:
        top_c = cat_rows[0]
        share = round((float(top_c["merchandise_value"]) / max(nmv, 1.0)) * 100, 1)
        briefing_points.append(f"Top merchandise category is '{top_c['category']}' contributing {share}% of net merchandise value.")
    if dr.get("punctuality_rate") is not None:
        briefing_points.append(
            f"Delivery punctuality is {round(float(dr['punctuality_rate']) * 100, 1)}% across {int(dr['shipped_orders']):,} shipments (avg {round(float(dr['avg_delivery_days']), 1)} days)."
        )
    if rr.get("avg_rating") is not None and int(rr.get("review_count") or 0) > 0:
        briefing_points.append(
            f"Customer review average is {round(float(rr['avg_rating']), 2)}/5.0 across {int(rr['review_count']):,} reviews."
        )

    payload = {
        "kpis": {
            "gmv": round(gmv, 2),
            "net_merchandise_value": round(nmv, 2),
            "platform_revenue": round(float(kpi["platform_revenue"]), 2) if kpi.get("platform_revenue") is not None else None,
            "contribution_margin": round(float(kpi["contribution_margin"]), 2) if kpi.get("contribution_margin") is not None else None,
            "total_orders": total_orders,
            "valid_orders": valid_orders,
            "cancelled_orders": int(kpi.get("cancelled_orders") or 0),
            "cancellation_rate_pct": round((int(kpi.get("cancelled_orders") or 0) / total_orders) * 100, 2) if total_orders else 0.0,
            "aov": aov,
            "gmv_mom_pct": gmv_mom_pct,
            "active_identified_customers": int(kpi.get("active_identified_customers") or 0),
            "repeat_purchase_rate_pct": round((repeat_buyers / total_buyers) * 100, 2) if total_buyers else 0.0,
            "inactive_90d_rate_pct": round((inactive_90 / total_buyers) * 100, 2) if total_buyers else 0.0,
            "new_vs_returning": {
                "one_time": int(cr.get("one_time_buyers") or 0),
                "repeat": repeat_buyers,
            },
            "punctuality_rate_pct": round(float(dr["punctuality_rate"]) * 100, 2) if dr.get("punctuality_rate") is not None else None,
            "avg_delivery_days": round(float(dr["avg_delivery_days"]), 2) if dr.get("avg_delivery_days") is not None else None,
            "avg_review_score": round(float(rr["avg_rating"]), 2) if rr.get("avg_rating") is not None else None,
            "review_count": int(rr.get("review_count") or 0),
            "roas": roas,
            "cac": cac,
        },
        "kpi_definitions": {
            "gmv": "Gross Merchandise Value = SUM(items_gross_amount + freight_amount) on non-cancelled orders.",
            "net_merchandise_value": "Net Merchandise Value = SUM(items_gross_amount - discount_amount) excluding freight and cancellations. Never equated with platform revenue.",
            "repeat_purchase_rate_pct": "Share of identified non-anonymous buyers with >= 2 valid orders.",
        },
        "monthly_trend": monthly_series,
        "top_categories": cat_rows,
        "briefing": briefing_points,
    }

    return build_envelope(
        dataset_id,
        analytical_grain="order_and_customer_aggregate",
        sample_size=valid_orders,
        methodology_note="KPIs computed from pre-aggregated fact_orders and fact_order_items to prevent fan-out double counting.",
        warnings=_dataset_warnings(meta),
        data=payload,
    )


def get_sales_intelligence(dataset_id: str) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    with get_read_conn() as conn:
        by_dow = fetch_dicts(
            conn,
            """
            SELECT
                STRFTIME(ordered_at, '%w') AS dow_num,
                STRFTIME(ordered_at, '%a') AS day_name,
                COUNT(*) AS orders,
                SUM(net_merchandise_value) AS sales
            FROM fact_orders
            WHERE dataset_id = ? AND NOT is_cancelled
            GROUP BY 1, 2
            ORDER BY 1
            """,
            [dataset_id],
        )
        by_payment = fetch_dicts(
            conn,
            """
            SELECT
                p.payment_type,
                COUNT(DISTINCT p.order_id) AS orders,
                SUM(p.payment_value) AS payment_total,
                AVG(p.installments) AS avg_installments
            FROM fact_payments p
            JOIN fact_orders o ON o.dataset_id = p.dataset_id AND o.order_id = p.order_id
            WHERE p.dataset_id = ? AND NOT o.is_cancelled
            GROUP BY 1
            ORDER BY payment_total DESC
            """,
            [dataset_id],
        )
        by_region = fetch_dicts(
            conn,
            """
            SELECT
                COALESCE(l.state, l.country, 'Unknown') AS region_label,
                COUNT(*) AS orders,
                SUM(o.net_merchandise_value) AS sales
            FROM fact_orders o
            LEFT JOIN dim_location l ON l.dataset_id = o.dataset_id AND l.location_key = o.location_key
            WHERE o.dataset_id = ? AND NOT o.is_cancelled
            GROUP BY 1
            ORDER BY sales DESC
            LIMIT 15
            """,
            [dataset_id],
        )
        daily = fetch_dicts(
            conn,
            """
            SELECT
                CAST(ordered_at AS DATE) AS order_date,
                COUNT(*) AS orders,
                SUM(net_merchandise_value) AS sales
            FROM fact_orders
            WHERE dataset_id = ? AND NOT is_cancelled
            GROUP BY 1
            ORDER BY 1
            """,
            [dataset_id],
        )
        sku_sales = fetch_dicts(
            conn,
            """
            SELECT product_key, SUM(gross_amount) AS sku_sales
            FROM fact_order_items
            WHERE dataset_id = ? AND NOT is_cancelled
            GROUP BY 1
            ORDER BY sku_sales DESC
            """,
            [dataset_id],
        )

    # Pareto 80/20 calculation
    total_sku_sales = sum(float(r["sku_sales"] or 0) for r in sku_sales) or 1.0
    cum = 0.0
    skus_for_80 = 0
    pareto_curve = []
    n_skus = len(sku_sales)
    for idx, r in enumerate(sku_sales, start=1):
        cum += float(r["sku_sales"] or 0)
        cum_pct = (cum / total_sku_sales) * 100.0
        if cum_pct <= 80.0:
            skus_for_80 = idx
        if idx <= 25 or idx == n_skus or idx % max(1, n_skus // 20) == 0:
            pareto_curve.append({
                "sku_pct": round((idx / max(n_skus, 1)) * 100.0, 1),
                "revenue_pct": round(cum_pct, 2),
            })

    # Robust MAD Z-score daily anomaly scan
    anomalies = []
    daily_clean = []
    if daily:
        vals = np.array([float(d["sales"]) for d in daily], dtype=float)
        med = float(np.median(vals))
        mad = float(np.median(np.abs(vals - med))) or 1.0
        for d in daily:
            s = float(d["sales"])
            z = round(0.6745 * (s - med) / mad, 2)
            dt_str = d["order_date"].isoformat() if hasattr(d["order_date"], "isoformat") else str(d["order_date"])
            row = {"date": dt_str, "orders": int(d["orders"]), "sales": round(s, 2), "robust_z": z}
            daily_clean.append(row)
            if abs(z) >= 3.5:
                anomalies.append(row)

    return build_envelope(
        dataset_id,
        analytical_grain="daily_order_and_sku",
        sample_size=len(daily_clean),
        methodology_note="Pareto 80/20 computed across non-cancelled SKUs; daily anomalies flagged via robust Median Absolute Deviation (|z| >= 3.5).",
        warnings=_dataset_warnings(meta),
        data={
            "seasonality_dow": by_dow,
            "payment_mix": by_payment,
            "regional_breakdown": by_region,
            "pareto_summary": {
                "total_skus": n_skus,
                "skus_driving_80pct": skus_for_80,
                "share_of_skus_pct": round((skus_for_80 / max(n_skus, 1)) * 100.0, 1),
            },
            "pareto_curve": pareto_curve,
            "daily_series": daily_clean[-180:],
            "anomalies": sorted(anomalies, key=lambda x: abs(x["robust_z"]), reverse=True)[:15],
        },
    )


def get_product_intelligence(dataset_id: str, limit: int = 100) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    with get_read_conn() as conn:
        sku_rows = fetch_dicts(
            conn,
            """
            SELECT
                i.product_key,
                COALESCE(p.sku_code, i.product_key) AS sku_code,
                COALESCE(p.product_name, i.product_key) AS product_name,
                COALESCE(p.category_name, 'Uncategorized') AS category_name,
                COUNT(DISTINCT i.order_id) AS order_count,
                SUM(i.quantity) AS units_sold,
                SUM(i.gross_amount) AS merchandise_value,
                AVG(i.unit_price) AS avg_unit_price
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled
            GROUP BY 1, 2, 3, 4
            ORDER BY merchandise_value DESC
            """,
            [dataset_id],
        )
        monthly_sku = fetch_dicts(
            conn,
            """
            SELECT
                i.product_key,
                STRFTIME(DATE_TRUNC('month', o.ordered_at), '%Y-%m') AS ym,
                SUM(i.quantity) AS qty
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled
            GROUP BY 1, 2
            ORDER BY 1, 2
            """,
            [dataset_id],
        )

    df = pd.DataFrame(sku_rows)
    if df.empty:
        return build_envelope(
            dataset_id,
            analytical_grain="sku",
            sample_size=0,
            methodology_note="No product line items available.",
            warnings=_dataset_warnings(meta),
            data={"matrix_counts": {}, "products": []},
        )

    total_val = float(df["merchandise_value"].sum()) or 1.0
    df["cum_share"] = df["merchandise_value"].cumsum() / total_val
    df["abc_class"] = np.where(df["cum_share"] <= 0.80, "A", np.where(df["cum_share"] <= 0.95, "B", "C"))

    mdf = pd.DataFrame(monthly_sku)
    xyz_map: dict[str, str] = {}
    lifecycle_map: dict[str, str] = {}
    if not mdf.empty:
        for pk, grp in mdf.groupby("product_key"):
            vals = grp["qty"].astype(float).values
            mean_v = float(np.mean(vals)) if len(vals) else 0.0
            cv = float(np.std(vals) / mean_v) if mean_v > 0 else 9.9
            xyz_map[str(pk)] = "X" if cv <= 0.5 else ("Y" if cv <= 1.0 else "Z")
            if len(vals) >= 4:
                half = len(vals) // 2
                first_h = float(np.mean(vals[:half]))
                second_h = float(np.mean(vals[half:]))
                ratio = second_h / max(first_h, 0.01)
                lifecycle_map[str(pk)] = "Growth" if ratio > 1.18 else ("Declining" if ratio < 0.82 else "Mature")
            else:
                lifecycle_map[str(pk)] = "Launch / Short History"

    df["xyz_class"] = df["product_key"].map(lambda k: xyz_map.get(str(k), "Z"))
    df["abc_xyz"] = df["abc_class"] + df["xyz_class"]
    df["lifecycle"] = df["product_key"].map(lambda k: lifecycle_map.get(str(k), "Mature"))
    df["merchandise_value"] = df["merchandise_value"].round(2)
    df["avg_unit_price"] = df["avg_unit_price"].round(2)

    matrix_counts = df["abc_xyz"].value_counts().to_dict()
    cat_summary = (
        df.groupby("category_name", as_index=False)
        .agg(skus=("product_key", "count"), units=("units_sold", "sum"), value=("merchandise_value", "sum"))
        .sort_values("value", ascending=False)
        .head(15)
        .to_dict("records")
    )

    return build_envelope(
        dataset_id,
        analytical_grain="sku",
        sample_size=int(len(df)),
        methodology_note="ABC classified by cumulative merchandise value (80/15/5%); XYZ by monthly demand coefficient of variation (CV <= 0.5 X, <= 1.0 Y, > 1.0 Z).",
        warnings=_dataset_warnings(meta),
        data={
            "matrix_counts": matrix_counts,
            "categories": cat_summary,
            "products": df.head(limit).drop(columns=["cum_share"]).to_dict("records"),
        },
    )
