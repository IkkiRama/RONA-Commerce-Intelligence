from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from app.config import get_settings
from app.warehouse.connectors.common import (
    clear_dataset_rows,
    download_file_cached,
    register_dataset,
    sha256_file,
)
from app.warehouse.security import pseudonymize_id
from app.warehouse.validation import populate_dim_date

DATASET_ID = "uci_retail_ii"
UCI_502_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
UCI_352_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
NON_MERCH_CODES = {"POST", "D", "M", "BANK CHARGES", "CRUK", "DOT", "AMAZONFEE", "S", "ADJUST", "ADJUST2", "B"}


def _load_uci_dataframe(raw_dir: Path, force_download: bool = False) -> tuple[pd.DataFrame, str, str]:
    zip_path = raw_dir / "online_retail_ii.zip"
    source_url = UCI_502_URL
    try:
        _, checksum, _ = download_file_cached(UCI_502_URL, zip_path, force=force_download, timeout_s=180.0)
    except Exception:
        zip_path = raw_dir / "online_retail.zip"
        source_url = UCI_352_URL
        _, checksum, _ = download_file_cached(UCI_352_URL, zip_path, force=force_download, timeout_s=180.0)

    extract_dir = raw_dir / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)

    csv_files = list(extract_dir.rglob("*.csv"))
    xlsx_files = list(extract_dir.rglob("*.xlsx"))

    if csv_files:
        df = pd.read_csv(csv_files[0], encoding="latin1", low_memory=False)
    elif xlsx_files:
        sheets = pd.read_excel(xlsx_files[0], sheet_name=None, engine="openpyxl")
        df = pd.concat(sheets.values(), ignore_index=True)
    else:
        raise FileNotFoundError("No CSV or XLSX file found inside UCI Online Retail archive.")

    # Normalize column names across UCI 502 and 352 schemas
    col_map = {
        "Invoice": "invoice",
        "InvoiceNo": "invoice",
        "StockCode": "stock_code",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoice_date",
        "Price": "unit_price",
        "UnitPrice": "unit_price",
        "Customer ID": "customer_id",
        "CustomerID": "customer_id",
        "Country": "country",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    return df, checksum, source_url


def ingest_uci_retail_ii(
    conn: duckdb.DuckDBPyConnection,
    force_download: bool = False,
) -> dict[str, Any]:
    settings = get_settings()
    raw_dir = settings.raw_dir / "uci"
    df, checksum, source_url = _load_uci_dataframe(raw_dir, force_download=force_download)

    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)

    df["invoice"] = df["invoice"].astype(str).str.strip()
    df["stock_code"] = df["stock_code"].astype(str).str.strip().str.upper()
    df["description"] = df["description"].fillna("Unspecified Giftware").astype(str).str.strip()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0).astype(float)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    df = df.dropna(subset=["invoice_date"])
    df["country"] = df["country"].fillna("United Kingdom").astype(str).str.strip()

    # Filter out non-merchandise accounting lines
    df = df[~df["stock_code"].isin(NON_MERCH_CODES)].copy()
    df = df[df["unit_price"] >= 0].copy()

    df["is_cancelled"] = df["invoice"].str.startswith("C") | (df["quantity"] <= 0)
    df["gross_amount"] = np.where(
        df["is_cancelled"],
        0.0,
        (df["quantity"] * df["unit_price"]).round(2),
    )

    # Pseudonymize customer IDs while preserving anonymous guest orders
    raw_cust = df["customer_id"]
    valid_cust_mask = raw_cust.notna() & (raw_cust.astype(str).str.strip() != "")
    unique_cust_ids = raw_cust[valid_cust_mask].astype(str).str.replace(r"\.0$", "", regex=True).unique()
    cust_map = {cid: pseudonymize_id(cid, "UCI") for cid in unique_cust_ids}

    clean_cust_str = raw_cust.astype(str).str.replace(r"\.0$", "", regex=True)
    df["customer_key"] = np.where(
        valid_cust_mask,
        clean_cust_str.map(cust_map),
        "UCI-ANON",
    )
    df["is_anonymous"] = ~valid_cust_mask

    # Channel & location dimensions
    conn.execute(
        "INSERT INTO dim_channel VALUES (?, ?, ?, ?)",
        [DATASET_ID, "DIRECT_ONLINE", "Direct Online Store", "Direct"],
    )

    loc_df = (
        df[["country"]]
        .drop_duplicates()
        .assign(
            dataset_id=DATASET_ID,
            location_key=lambda x: "LOC-" + x["country"].str.upper().str.replace(r"[^A-Z0-9]+", "_", regex=True),
            city=None,
            state=lambda x: x["country"],
            region=lambda x: np.where(x["country"] == "United Kingdom", "Domestic UK", "International"),
            lat=None,
            lon=None,
        )[["dataset_id", "location_key", "city", "state", "region", "country", "lat", "lon"]]
    )
    conn.register("_uci_loc", loc_df)
    conn.execute("INSERT INTO dim_location SELECT * FROM _uci_loc")
    conn.unregister("_uci_loc")

    loc_lookup = dict(zip(loc_df["country"], loc_df["location_key"]))
    df["location_key"] = df["country"].map(loc_lookup)

    # dim_customer
    cust_meta = (
        df[~df["is_anonymous"]]
        .groupby("customer_key", as_index=False)
        .agg(
            country=("country", "first"),
            first_order_date=("invoice_date", "min"),
        )
    )
    cust_dim = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "customer_key": cust_meta["customer_key"],
        "pseudo_id": cust_meta["customer_key"],
        "region": np.where(cust_meta["country"] == "United Kingdom", "Domestic UK", "International"),
        "state": cust_meta["country"],
        "city": None,
        "country": cust_meta["country"],
        "first_order_date": cust_meta["first_order_date"].dt.date,
        "acquisition_channel": "Direct Online Store",
        "is_synthetic": False,
    })
    # Add anonymous bucket row so FK joins stay clean
    anon_row = pd.DataFrame([{
        "dataset_id": DATASET_ID,
        "customer_key": "UCI-ANON",
        "pseudo_id": "UCI-ANON",
        "region": "Unknown",
        "state": "Unknown",
        "city": None,
        "country": "United Kingdom",
        "first_order_date": df["invoice_date"].min().date(),
        "acquisition_channel": "Guest Checkout",
        "is_synthetic": False,
    }])
    cust_dim = pd.concat([cust_dim, anon_row], ignore_index=True)
    conn.register("_uci_cust", cust_dim)
    conn.execute("INSERT INTO dim_customer SELECT * FROM _uci_cust")
    conn.unregister("_uci_cust")

    # dim_product (coarse category derivation from description keywords for honest taxonomy)
    prod_meta = (
        df.groupby("stock_code", as_index=False)
        .agg(
            product_name=("description", "first"),
            list_price=("unit_price", "median"),
        )
    )

    def _categorize_giftware(name: str) -> str:
        u = name.upper()
        if any(k in u for k in ("BAG", "LUNCH", "POUCH", "SHOPPER", "TOTE")):
            return "Bags & Carry"
        if any(k in u for k in ("CHRISTMAS", "ADVENT", "XMAS", "TREE", "SANTA")):
            return "Seasonal & Holiday"
        if any(k in u for k in ("MUG", "CUP", "TEA", "PLATE", "BOWL", "CAKE", "KITCHEN")):
            return "Kitchen & Dining"
        if any(k in u for k in ("CANDLE", "LIGHT", "LANTERN", "HOLDER", "T-LIGHT")):
            return "Lighting & Candles"
        if any(k in u for k in ("SIGN", "WALL", "FRAME", "CLOCK", "DECOR", "BUNTING", "HEART")):
            return "Home Decor"
        if any(k in u for k in ("CARD", "WRAP", "RIBBON", "NOTEBOOK", "PEN", "PAPER", "STICKER")):
            return "Stationery & Wrap"
        return "Giftware & Misc"

    prod_dim = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "product_key": prod_meta["stock_code"],
        "sku_code": prod_meta["stock_code"],
        "product_name": prod_meta["product_name"].str.slice(0, 120),
        "category_name": prod_meta["product_name"].map(_categorize_giftware),
        "subcategory_name": "Giftware",
        "unit_cost": None,
        "list_price": prod_meta["list_price"].round(2),
        "weight_g": None,
    })
    conn.register("_uci_prod", prod_dim)
    conn.execute("INSERT INTO dim_product SELECT * FROM _uci_prod")
    conn.unregister("_uci_prod")

    # fact_order_items (1 row per line)
    df["line_number"] = df.groupby("invoice").cumcount() + 1
    items_df = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": df["invoice"],
        "line_number": df["line_number"].astype(int),
        "product_key": df["stock_code"],
        "seller_key": None,
        "quantity": df["quantity"].astype(int),
        "unit_price": df["unit_price"].round(2),
        "gross_amount": df["gross_amount"].round(2),
        "discount_amount": 0.0,
        "freight_amount": 0.0,
        "unit_cost": None,
        "is_cancelled": df["is_cancelled"].astype(bool),
    })
    conn.register("_uci_items", items_df)
    conn.execute("INSERT INTO fact_order_items SELECT * FROM _uci_items")
    conn.unregister("_uci_items")

    # fact_orders (1 row per invoice — pre-aggregated to prevent fan-out)
    ord_agg = (
        df.groupby("invoice", as_index=False)
        .agg(
            customer_key=("customer_key", "first"),
            location_key=("location_key", "first"),
            ordered_at=("invoice_date", "min"),
            item_count=("quantity", lambda s: int(np.maximum(s, 0).sum())),
            distinct_sku_count=("stock_code", "nunique"),
            items_gross_amount=("gross_amount", "sum"),
            is_cancelled=("is_cancelled", "all"),
            is_anonymous_customer=("is_anonymous", "first"),
        )
    )
    orders_df = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": ord_agg["invoice"],
        "customer_key": ord_agg["customer_key"],
        "channel_key": "DIRECT_ONLINE",
        "location_key": ord_agg["location_key"],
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
        "is_returned": ord_agg["is_cancelled"].astype(bool),
        "is_anonymous_customer": ord_agg["is_anonymous_customer"].astype(bool),
    })
    conn.register("_uci_orders", orders_df)
    conn.execute("INSERT INTO fact_orders SELECT * FROM _uci_orders")
    conn.unregister("_uci_orders")

    min_d = str(orders_df["ordered_at"].min().date())
    max_d = str(orders_df["ordered_at"].max().date())
    summary = {
        "orders": int(len(orders_df)),
        "order_items": int(len(items_df)),
        "identified_customers": int(len(cust_meta)),
        "products": int(len(prod_dim)),
        "source_url": source_url,
    }
    register_dataset(
        conn,
        dataset_id=DATASET_ID,
        name="UCI Online Retail II",
        source_type="uci_archive",
        provenance_mode="empirical",
        license_name="CC BY 4.0",
        currency="GBP",
        min_date=min_d,
        max_date=max_d,
        supports_events=False,
        supports_uplift=False,
        supports_reviews=False,
        supports_delivery=False,
        supports_inventory=False,
        supports_margins=False,
        row_summary=summary,
        checksum=checksum,
        status="ready",
    )
    return summary
