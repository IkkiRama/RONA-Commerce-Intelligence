from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from app.warehouse.connectors.common import clear_dataset_rows, register_dataset
from app.warehouse.security import pseudonymize_id
from app.warehouse.validation import populate_dim_date

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}


def ingest_uploaded_file(
    conn: duckdb.DuckDBPyConnection,
    file_path: Path,
    dataset_name: str,
    currency: str = "USD",
) -> dict[str, Any]:
    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported upload extension {file_path.suffix}. Allowed: CSV, XLSX.")
    if file_path.stat().st_size > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded file exceeds 25 MB safety limit.")

    if file_path.suffix.lower() == ".csv":
        df = pd.read_csv(file_path, low_memory=False)
    else:
        df = pd.read_excel(file_path, engine="openpyxl")

    lower_cols = {c.lower().strip(): c for c in df.columns}
    required_aliases = {
        "order_id": ["order_id", "invoice", "invoiceno", "transaction_id"],
        "ordered_at": ["ordered_at", "order_date", "invoicedate", "date", "timestamp"],
        "product_key": ["product_key", "sku", "stockcode", "product_id", "item"],
        "quantity": ["quantity", "qty", "units"],
        "unit_price": ["unit_price", "price", "unitprice", "amount"],
    }
    resolved: dict[str, str] = {}
    for target, aliases in required_aliases.items():
        match = next((lower_cols[a] for a in aliases if a in lower_cols), None)
        if not match:
            raise ValueError(f"Missing required column for '{target}'. Expected one of: {', '.join(aliases)}")
        resolved[target] = match

    cust_col = next((lower_cols[a] for a in ["customer_id", "customerid", "customer", "buyer_id"] if a in lower_cols), None)
    cat_col = next((lower_cols[a] for a in ["category", "category_name", "department"] if a in lower_cols), None)

    safe_slug = "".join(ch if ch.isalnum() else "_" for ch in dataset_name.lower()).strip("_")[:28] or "custom"
    dataset_id = f"upload_{safe_slug}"

    populate_dim_date(conn)
    clear_dataset_rows(conn, dataset_id)

    work = pd.DataFrame({
        "order_id": df[resolved["order_id"]].astype(str).str.strip(),
        "ordered_at": pd.to_datetime(df[resolved["ordered_at"]], errors="coerce"),
        "product_key": df[resolved["product_key"]].astype(str).str.strip(),
        "quantity": pd.to_numeric(df[resolved["quantity"]], errors="coerce").fillna(1).astype(int),
        "unit_price": pd.to_numeric(df[resolved["unit_price"]], errors="coerce").fillna(0.0).astype(float),
        "category_name": df[cat_col].astype(str) if cat_col else "Uploaded Catalog",
        "raw_customer": df[cust_col].astype(str) if cust_col else None,
    }).dropna(subset=["ordered_at"])

    if work.empty:
        raise ValueError("Uploaded dataset contains 0 valid rows with parseable dates.")

    work["is_cancelled"] = work["quantity"] <= 0
    work["gross_amount"] = np.where(work["is_cancelled"], 0.0, (work["quantity"] * work["unit_price"]).round(2))
    if cust_col:
        work["customer_key"] = work["raw_customer"].map(lambda c: pseudonymize_id(c, "UPL"))
        work["is_anonymous"] = work["raw_customer"].isna()
    else:
        work["customer_key"] = "UPL-ANON"
        work["is_anonymous"] = True

    conn.execute("INSERT INTO dim_channel VALUES (?, 'UPLOAD_CH', 'Authorized Upload', 'Upload')", [dataset_id])
    conn.execute("INSERT INTO dim_location VALUES (?, 'UPL-LOC', NULL, 'Uploaded', 'Global', 'Global', NULL, NULL)", [dataset_id])

    cust_agg = work.groupby("customer_key", as_index=False).agg(first_order_date=("ordered_at", "min"))
    cust_dim = pd.DataFrame({
        "dataset_id": dataset_id,
        "customer_key": cust_agg["customer_key"],
        "pseudo_id": cust_agg["customer_key"],
        "region": "Global",
        "state": "Uploaded",
        "city": None,
        "country": "Global",
        "first_order_date": cust_agg["first_order_date"].dt.date,
        "acquisition_channel": "Authorized Upload",
        "is_synthetic": False,
    })
    conn.register("_upl_cust", cust_dim)
    conn.execute("INSERT INTO dim_customer SELECT * FROM _upl_cust")
    conn.unregister("_upl_cust")

    prod_agg = work.groupby("product_key", as_index=False).agg(category_name=("category_name", "first"), list_price=("unit_price", "median"))
    prod_dim = pd.DataFrame({
        "dataset_id": dataset_id,
        "product_key": prod_agg["product_key"],
        "sku_code": prod_agg["product_key"],
        "product_name": prod_agg["product_key"],
        "category_name": prod_agg["category_name"],
        "subcategory_name": "Uploaded",
        "unit_cost": None,
        "list_price": prod_agg["list_price"].round(2),
        "weight_g": None,
    })
    conn.register("_upl_prod", prod_dim)
    conn.execute("INSERT INTO dim_product SELECT * FROM _upl_prod")
    conn.unregister("_upl_prod")

    work["line_number"] = work.groupby("order_id").cumcount() + 1
    items_df = pd.DataFrame({
        "dataset_id": dataset_id,
        "order_id": work["order_id"],
        "line_number": work["line_number"].astype(int),
        "product_key": work["product_key"],
        "seller_key": None,
        "quantity": work["quantity"].astype(int),
        "unit_price": work["unit_price"].round(2),
        "gross_amount": work["gross_amount"].round(2),
        "discount_amount": 0.0,
        "freight_amount": 0.0,
        "unit_cost": None,
        "is_cancelled": work["is_cancelled"].astype(bool),
    })
    conn.register("_upl_items", items_df)
    conn.execute("INSERT INTO fact_order_items SELECT * FROM _upl_items")
    conn.unregister("_upl_items")

    ord_agg = work.groupby("order_id", as_index=False).agg(
        customer_key=("customer_key", "first"),
        ordered_at=("ordered_at", "min"),
        item_count=("quantity", lambda s: int(np.maximum(s, 0).sum())),
        distinct_sku_count=("product_key", "nunique"),
        items_gross_amount=("gross_amount", "sum"),
        is_cancelled=("is_cancelled", "all"),
        is_anonymous=("is_anonymous", "first"),
    )
    orders_df = pd.DataFrame({
        "dataset_id": dataset_id,
        "order_id": ord_agg["order_id"],
        "customer_key": ord_agg["customer_key"],
        "channel_key": "UPLOAD_CH",
        "location_key": "UPL-LOC",
        "order_status": np.where(ord_agg["is_cancelled"], "cancelled", "completed"),
        "ordered_at": ord_agg["ordered_at"],
        "approved_at": ord_agg["ordered_at"],
        "shipped_at": None,
        "delivered_at": None,
        "estimated_delivery_at": None,
        "item_count": ord_agg["item_count"].astype(int),
        "distinct_sku_count": ord_agg["distinct_sku_count"].astype(int),
        "items_gross_amount": ord_agg["items_gross_amount"].round(2),
        "discount_amount": 0.0,
        "freight_amount": 0.0,
        "net_merchandise_value": ord_agg["items_gross_amount"].round(2),
        "cogs_amount": None,
        "platform_revenue_amount": None,
        "contribution_margin_amount": None,
        "is_cancelled": ord_agg["is_cancelled"].astype(bool),
        "is_returned": False,
        "is_anonymous_customer": ord_agg["is_anonymous"].astype(bool),
    })
    conn.register("_upl_orders", orders_df)
    conn.execute("INSERT INTO fact_orders SELECT * FROM _upl_orders")
    conn.unregister("_upl_orders")

    checksum = hashlib.sha256(file_path.read_bytes()).hexdigest()
    summary = {"orders": int(len(orders_df)), "order_items": int(len(items_df)), "customers": int(len(cust_dim)), "products": int(len(prod_dim))}
    register_dataset(
        conn,
        dataset_id=dataset_id,
        name=dataset_name,
        source_type="user_upload",
        provenance_mode="empirical",
        license_name="User Authorized Upload",
        currency=currency,
        min_date=str(orders_df["ordered_at"].min().date()),
        max_date=str(orders_df["ordered_at"].max().date()),
        row_summary=summary,
        checksum=checksum,
        status="ready",
    )
    return {"dataset_id": dataset_id, **summary}
