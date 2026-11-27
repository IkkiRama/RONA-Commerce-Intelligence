from __future__ import annotations

from typing import Any
import duckdb
import pandas as pd

from app.warehouse.db import fetch_dicts


def _scalar(conn: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> Any:
    cur = conn.cursor()
    try:
        row = cur.execute(sql, params).fetchone()
        return row[0] if row else None
    finally:
        cur.close()


def _row(conn: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> tuple[Any, ...] | None:
    cur = conn.cursor()
    try:
        return cur.execute(sql, params).fetchone()
    finally:
        cur.close()


def populate_dim_date(conn: duckdb.DuckDBPyConnection, min_date: str = "2009-01-01", max_date: str = "2030-12-31") -> None:
    count = _scalar(conn, "SELECT COUNT(*) FROM dim_date")
    if count and count > 0:
        return
    dates = pd.date_range(min_date, max_date, freq="D")
    df = pd.DataFrame({
        "date_key": dates.date,
        "year": dates.year,
        "quarter": dates.quarter,
        "month": dates.month,
        "month_name": dates.strftime("%b"),
        "week_of_year": dates.isocalendar().week.astype(int),
        "day_of_week": dates.dayofweek,
        "is_weekend": dates.dayofweek >= 5,
    })
    conn.register("_tmp_dates", df)
    conn.execute("INSERT OR IGNORE INTO dim_date SELECT * FROM _tmp_dates")
    conn.unregister("_tmp_dates")


def validate_dataset_integrity(conn: duckdb.DuckDBPyConnection, dataset_id: str) -> dict[str, Any]:
    """Run relational integrity, grain reconciliation, and financial sanity checks."""
    checks: list[dict[str, Any]] = []

    # 1. Duplicate primary key checks on orders
    dup_orders = _scalar(
        conn,
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_orders WHERE dataset_id = ?",
        [dataset_id],
    )
    checks.append({
        "check": "unique_order_grain",
        "passed": dup_orders == 0,
        "value": int(dup_orders),
        "detail": "1 row per (dataset_id, order_id) in fact_orders",
    })

    # 2. Item-to-Order gross reconciliation (prevents fan-out double counting)
    recon = _row(
        conn,
        """
        WITH item_agg AS (
            SELECT order_id, SUM(CASE WHEN NOT is_cancelled THEN gross_amount ELSE 0 END) AS item_sum
            FROM fact_order_items
            WHERE dataset_id = ?
            GROUP BY order_id
        ),
        ord AS (
            SELECT order_id, items_gross_amount
            FROM fact_orders
            WHERE dataset_id = ? AND NOT is_cancelled
        )
        SELECT
            COALESCE(SUM(ord.items_gross_amount), 0) AS ord_total,
            COALESCE(SUM(item_agg.item_sum), 0) AS item_total,
            COUNT(*) AS order_count
        FROM ord
        LEFT JOIN item_agg ON ord.order_id = item_agg.order_id
        """,
        [dataset_id, dataset_id],
    )
    ord_total = float(recon[0] or 0.0)
    item_total = float(recon[1] or 0.0)
    diff = abs(ord_total - item_total)
    has_items = _scalar(
        conn, "SELECT COUNT(*) FROM fact_order_items WHERE dataset_id = ?", [dataset_id]
    ) > 0

    if has_items:
        checks.append({
            "check": "order_item_gross_reconciliation",
            "passed": diff <= max(1.0, 0.001 * max(ord_total, 1.0)),
            "value": round(diff, 4),
            "detail": f"fact_orders={ord_total:.2f} vs fact_order_items={item_total:.2f}",
        })

    # 3. Timestamp monotonicity (delivered_at >= ordered_at when both exist)
    bad_ts = _scalar(
        conn,
        """
        SELECT COUNT(*) FROM fact_orders
        WHERE dataset_id = ? AND delivered_at IS NOT NULL AND delivered_at < ordered_at
        """,
        [dataset_id],
    )
    checks.append({
        "check": "timestamp_monotonicity",
        "passed": bad_ts == 0,
        "value": int(bad_ts),
        "detail": "delivered_at >= ordered_at for valid shipments",
    })

    # 4. Null / anonymous customer ratio
    cust_stats = _row(
        conn,
        """
        SELECT
            COUNT(*) AS total_orders,
            SUM(CASE WHEN is_anonymous_customer OR customer_key IS NULL THEN 1 ELSE 0 END) AS anon_orders
        FROM fact_orders
        WHERE dataset_id = ?
        """,
        [dataset_id],
    )
    total_orders = int(cust_stats[0] or 0)
    anon_orders = int(cust_stats[1] or 0)
    checks.append({
        "check": "anonymous_customer_disclosure",
        "passed": True,
        "value": round((anon_orders / total_orders) * 100, 2) if total_orders else 0.0,
        "detail": f"{anon_orders}/{total_orders} orders have anonymous buyer IDs",
    })

    # 5. Negative merchandise price check on active non-cancelled items
    neg_items = _scalar(
        conn,
        """
        SELECT COUNT(*) FROM fact_order_items
        WHERE dataset_id = ? AND NOT is_cancelled AND unit_price < 0
        """,
        [dataset_id],
    )
    checks.append({
        "check": "non_negative_active_prices",
        "passed": neg_items == 0,
        "value": int(neg_items),
        "detail": "Active order lines must have unit_price >= 0",
    })

    all_passed = all(c["passed"] for c in checks)
    return {
        "dataset_id": dataset_id,
        "all_passed": all_passed,
        "checks": checks,
    }


def list_data_quality_reports(conn: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    datasets = fetch_dicts(conn, "SELECT dataset_id, name, provenance_mode FROM dim_dataset ORDER BY dataset_id")
    reports = []
    for ds in datasets:
        rep = validate_dataset_integrity(conn, ds["dataset_id"])
        rep["name"] = ds["name"]
        rep["provenance_mode"] = ds["provenance_mode"]
        reports.append(rep)
    return reports
