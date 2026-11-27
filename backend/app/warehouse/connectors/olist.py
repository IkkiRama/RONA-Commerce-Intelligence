from __future__ import annotations

import hashlib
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
)
from app.warehouse.security import pseudonymize_id
from app.warehouse.validation import populate_dim_date

DATASET_ID = "olist_brazil"
OLIST_BASE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
OLIST_FILES = [
    "olist_customers_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
    "olist_geolocation_dataset.csv",
]

BRAZIL_REGIONS = {
    "SP": "Southeast", "RJ": "Southeast", "MG": "Southeast", "ES": "Southeast",
    "PR": "South", "SC": "South", "RS": "South",
    "BA": "Northeast", "PE": "Northeast", "CE": "Northeast", "MA": "Northeast",
    "PB": "Northeast", "RN": "Northeast", "AL": "Northeast", "SE": "Northeast", "PI": "Northeast",
    "DF": "Center-West", "GO": "Center-West", "MT": "Center-West", "MS": "Center-West",
    "AM": "North", "PA": "North", "RO": "North", "TO": "North", "AC": "North", "AP": "North", "RR": "North",
}


def ingest_olist_brazil(
    conn: duckdb.DuckDBPyConnection,
    force_download: bool = False,
) -> dict[str, Any]:
    settings = get_settings()
    raw_dir = settings.raw_dir / "olist"
    checksums: list[str] = []

    paths: dict[str, Path] = {}
    for fname in OLIST_FILES:
        dest = raw_dir / fname
        _, digest, _ = download_file_cached(
            f"{OLIST_BASE_URL}/{fname}",
            dest,
            force=force_download,
            timeout_s=180.0,
        )
        paths[fname] = dest
        checksums.append(digest)

    combined_checksum = hashlib.sha256("|".join(checksums).encode("utf-8")).hexdigest()
    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)

    customers = pd.read_csv(paths["olist_customers_dataset.csv"], dtype={"customer_zip_code_prefix": str})
    orders = pd.read_csv(paths["olist_orders_dataset.csv"])
    items = pd.read_csv(paths["olist_order_items_dataset.csv"])
    payments = pd.read_csv(paths["olist_order_payments_dataset.csv"])
    reviews = pd.read_csv(paths["olist_order_reviews_dataset.csv"])
    products = pd.read_csv(paths["olist_products_dataset.csv"])
    sellers = pd.read_csv(paths["olist_sellers_dataset.csv"], dtype={"seller_zip_code_prefix": str})
    cat_trans = pd.read_csv(paths["product_category_name_translation.csv"])

    # Aggregate geolocation at state level (privacy-safe & avoids memory blowup)
    geo = pd.read_csv(paths["olist_geolocation_dataset.csv"], usecols=["geolocation_state", "geolocation_lat", "geolocation_lng"])
    state_geo = (
        geo.groupby("geolocation_state", as_index=False)
        .agg(lat=("geolocation_lat", "median"), lon=("geolocation_lng", "median"))
    )
    state_lat_map = dict(zip(state_geo["geolocation_state"], state_geo["lat"]))
    state_lon_map = dict(zip(state_geo["geolocation_state"], state_geo["lon"]))

    conn.execute(
        "INSERT INTO dim_channel VALUES (?, ?, ?, ?)",
        [DATASET_ID, "MARKETPLACE_BR", "Olist Marketplace", "Marketplace"],
    )

    # Map per-order customer_id -> customer_unique_id -> pseudonymized customer_key
    uniq_ids = customers["customer_unique_id"].astype(str).unique()
    cust_key_map = {uid: pseudonymize_id(uid, "OLIST") for uid in uniq_ids}
    customers["customer_key"] = customers["customer_unique_id"].astype(str).map(cust_key_map)
    order_cust_map = dict(zip(customers["customer_id"], customers["customer_key"]))
    order_state_map = dict(zip(customers["customer_id"], customers["customer_state"]))
    order_city_map = dict(zip(customers["customer_id"], customers["customer_city"]))

    # dim_location (state level)
    states = sorted(set(customers["customer_state"].dropna().astype(str)).union(set(sellers["seller_state"].dropna().astype(str))))
    loc_rows = [
        {
            "dataset_id": DATASET_ID,
            "location_key": f"BR-{st}",
            "city": None,
            "state": st,
            "region": BRAZIL_REGIONS.get(st, "Other"),
            "country": "Brazil",
            "lat": float(state_lat_map.get(st)) if st in state_lat_map else None,
            "lon": float(state_lon_map.get(st)) if st in state_lon_map else None,
        }
        for st in states
    ]
    conn.register("_ol_loc", pd.DataFrame(loc_rows))
    conn.execute("INSERT INTO dim_location SELECT * FROM _ol_loc")
    conn.unregister("_ol_loc")

    # Timestamps
    for col in [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    orders["customer_key"] = orders["customer_id"].map(order_cust_map)
    orders["customer_state"] = orders["customer_id"].map(order_state_map).fillna("SP")
    orders["customer_city"] = orders["customer_id"].map(order_city_map).fillna("sao paulo")

    # dim_customer
    cust_first = (
        orders.groupby("customer_key", as_index=False)
        .agg(
            state=("customer_state", "first"),
            city=("customer_city", "first"),
            first_order_date=("order_purchase_timestamp", "min"),
        )
    )
    cust_dim = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "customer_key": cust_first["customer_key"],
        "pseudo_id": cust_first["customer_key"],
        "region": cust_first["state"].map(lambda s: BRAZIL_REGIONS.get(str(s), "Other")),
        "state": cust_first["state"],
        "city": cust_first["city"].astype(str).str.title(),
        "country": "Brazil",
        "first_order_date": cust_first["first_order_date"].dt.date,
        "acquisition_channel": "Olist Marketplace",
        "is_synthetic": False,
    })
    conn.register("_ol_cust", cust_dim)
    conn.execute("INSERT INTO dim_customer SELECT * FROM _ol_cust")
    conn.unregister("_ol_cust")

    # dim_seller
    seller_ids = sellers["seller_id"].astype(str).unique()
    seller_key_map = {sid: pseudonymize_id(sid, "SELLER") for sid in seller_ids}
    sellers["seller_key"] = sellers["seller_id"].astype(str).map(seller_key_map)
    seller_state_map = dict(zip(sellers["seller_id"], sellers["seller_state"]))
    seller_dim = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "seller_key": sellers["seller_key"],
        "seller_pseudo_name": sellers["seller_key"],
        "city": sellers["seller_city"].fillna("").astype(str).str.title(),
        "state": sellers["seller_state"].fillna("SP"),
        "country": "Brazil",
    })
    conn.register("_ol_seller", seller_dim)
    conn.execute("INSERT INTO dim_seller SELECT * FROM _ol_seller")
    conn.unregister("_ol_seller")

    # dim_product
    products = products.merge(cat_trans, on="product_category_name", how="left")
    products["cat_en"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("uncategorized")
        .astype(str)
        .str.replace("_", " ")
        .str.title()
    )
    prod_price = items.groupby("product_id", as_index=False).agg(median_price=("price", "median"))
    products = products.merge(prod_price, on="product_id", how="left")
    prod_dim = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "product_key": products["product_id"],
        "sku_code": products["product_id"].str.slice(0, 16),
        "product_name": products["cat_en"] + " · " + products["product_id"].str.slice(0, 6),
        "category_name": products["cat_en"],
        "subcategory_name": products["product_category_name"].fillna("geral"),
        "unit_cost": None,
        "list_price": products["median_price"].fillna(0.0).round(2),
        "weight_g": products["product_weight_g"].fillna(0.0),
    })
    conn.register("_ol_prod", prod_dim)
    conn.execute("INSERT INTO dim_product SELECT * FROM _ol_prod")
    conn.unregister("_ol_prod")

    # Pre-aggregate items onto orders to avoid fan-out
    items["seller_key"] = items["seller_id"].map(seller_key_map)
    ord_is_cancel = orders.set_index("order_id")["order_status"].isin(["canceled", "unavailable"]).to_dict()
    items["is_cancelled"] = items["order_id"].map(lambda oid: bool(ord_is_cancel.get(oid, False)))

    fact_items = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": items["order_id"],
        "line_number": items["order_item_id"].astype(int),
        "product_key": items["product_id"],
        "seller_key": items["seller_key"],
        "quantity": 1,
        "unit_price": items["price"].round(2),
        "gross_amount": np.where(items["is_cancelled"], 0.0, items["price"].round(2)),
        "discount_amount": 0.0,
        "freight_amount": items["freight_value"].round(2),
        "unit_cost": None,
        "is_cancelled": items["is_cancelled"],
    })
    conn.register("_ol_items", fact_items)
    conn.execute("INSERT INTO fact_order_items SELECT * FROM _ol_items")
    conn.unregister("_ol_items")

    item_agg = (
        fact_items.groupby("order_id", as_index=False)
        .agg(
            item_count=("quantity", "sum"),
            distinct_sku_count=("product_key", "nunique"),
            items_gross_amount=("gross_amount", "sum"),
            freight_amount=("freight_amount", "sum"),
            primary_seller_key=("seller_key", "first"),
        )
    )
    orders_merged = orders.merge(item_agg, on="order_id", how="left")
    orders_merged["is_cancelled"] = orders_merged["order_status"].isin(["canceled", "unavailable"])
    orders_merged["item_count"] = orders_merged["item_count"].fillna(0).astype(int)
    orders_merged["distinct_sku_count"] = orders_merged["distinct_sku_count"].fillna(0).astype(int)
    orders_merged["items_gross_amount"] = orders_merged["items_gross_amount"].fillna(0.0).round(2)
    orders_merged["freight_amount"] = orders_merged["freight_amount"].fillna(0.0).round(2)

    # Fix occasional Olist edge-case rows where delivered_at < purchase timestamp
    bad_deliv = (
        orders_merged["order_delivered_customer_date"].notna()
        & (orders_merged["order_delivered_customer_date"] < orders_merged["order_purchase_timestamp"])
    )
    orders_merged.loc[bad_deliv, "order_delivered_customer_date"] = pd.NaT

    fact_orders = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": orders_merged["order_id"],
        "customer_key": orders_merged["customer_key"],
        "channel_key": "MARKETPLACE_BR",
        "location_key": "BR-" + orders_merged["customer_state"].astype(str),
        "order_status": orders_merged["order_status"],
        "ordered_at": orders_merged["order_purchase_timestamp"],
        "approved_at": orders_merged["order_approved_at"],
        "shipped_at": orders_merged["order_delivered_carrier_date"],
        "delivered_at": orders_merged["order_delivered_customer_date"],
        "estimated_delivery_at": orders_merged["order_estimated_delivery_date"],
        "item_count": orders_merged["item_count"],
        "distinct_sku_count": orders_merged["distinct_sku_count"],
        "items_gross_amount": orders_merged["items_gross_amount"],
        "discount_amount": 0.0,
        "freight_amount": orders_merged["freight_amount"],
        "net_merchandise_value": orders_merged["items_gross_amount"],
        "cogs_amount": None,
        "platform_revenue_amount": None,
        "contribution_margin_amount": None,
        "is_cancelled": orders_merged["is_cancelled"],
        "is_returned": False,
        "is_anonymous_customer": False,
    })
    conn.register("_ol_orders", fact_orders)
    conn.execute("INSERT INTO fact_orders SELECT * FROM _ol_orders")
    conn.unregister("_ol_orders")

    # fact_payments
    fact_pay = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": payments["order_id"],
        "payment_seq": payments["payment_sequential"].astype(int),
        "payment_type": payments["payment_type"].fillna("other"),
        "installments": payments["payment_installments"].fillna(1).astype(int),
        "payment_value": payments["payment_value"].fillna(0.0).round(2),
    })
    conn.register("_ol_pay", fact_pay)
    conn.execute("INSERT INTO fact_payments SELECT * FROM _ol_pay")
    conn.unregister("_ol_pay")

    # fact_shipments
    item_seller_first = items.groupby("order_id", as_index=False).agg(
        seller_id=("seller_id", "first"),
        seller_key=("seller_key", "first"),
    )
    ship_df = orders_merged.merge(item_seller_first, on="order_id", how="inner")
    carrier_days = (ship_df["order_delivered_carrier_date"] - ship_df["order_purchase_timestamp"]).dt.total_seconds() / 86400.0
    total_days = (ship_df["order_delivered_customer_date"] - ship_df["order_purchase_timestamp"]).dt.total_seconds() / 86400.0
    delay_days = (ship_df["order_delivered_customer_date"] - ship_df["order_estimated_delivery_date"]).dt.total_seconds() / 86400.0
    fact_ship = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "order_id": ship_df["order_id"],
        "seller_key": ship_df["seller_key"],
        "carrier_days": carrier_days.where(carrier_days >= 0),
        "total_delivery_days": total_days.where(total_days >= 0),
        "delay_days": delay_days,
        "is_late": np.where(delay_days.notna(), delay_days > 0, None),
        "origin_state": ship_df["seller_id"].map(seller_state_map),
        "dest_state": ship_df["customer_state"],
        "freight_value": ship_df["freight_amount"].round(2),
    })
    conn.register("_ol_ship", fact_ship)
    conn.execute("INSERT INTO fact_shipments SELECT * FROM _ol_ship")
    conn.unregister("_ol_ship")

    # fact_reviews (Portuguese language preserved!)
    ord_lookup = orders_merged.set_index("order_id")[["customer_key", "primary_seller_key"]].to_dict("index")
    item_prod_first = items.groupby("order_id")["product_id"].first().to_dict()
    reviews = reviews.drop_duplicates(subset=["review_id"]).copy()
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
    fact_rev = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "review_id": reviews["review_id"],
        "order_id": reviews["order_id"],
        "customer_key": reviews["order_id"].map(lambda o: ord_lookup.get(o, {}).get("customer_key")),
        "product_key": reviews["order_id"].map(item_prod_first),
        "seller_key": reviews["order_id"].map(lambda o: ord_lookup.get(o, {}).get("primary_seller_key")),
        "rating": reviews["review_score"].fillna(3).astype(int),
        "review_title": reviews["review_comment_title"].fillna(""),
        "review_text": reviews["review_comment_message"].fillna(""),
        "language_code": "pt",
        "created_at": reviews["review_creation_date"],
    })
    conn.register("_ol_rev", fact_rev)
    conn.execute("INSERT INTO fact_reviews SELECT * FROM _ol_rev")
    conn.unregister("_ol_rev")

    min_d = str(fact_orders["ordered_at"].min().date())
    max_d = str(fact_orders["ordered_at"].max().date())
    summary = {
        "orders": int(len(fact_orders)),
        "order_items": int(len(fact_items)),
        "customers": int(len(cust_dim)),
        "products": int(len(prod_dim)),
        "sellers": int(len(seller_dim)),
        "reviews": int(len(fact_rev)),
    }
    register_dataset(
        conn,
        dataset_id=DATASET_ID,
        name="Olist Brazilian E-Commerce",
        source_type="olist_public",
        provenance_mode="empirical",
        license_name="CC BY-NC-SA 4.0",
        currency="BRL",
        min_date=min_d,
        max_date=max_d,
        supports_events=False,
        supports_uplift=False,
        supports_reviews=True,
        supports_delivery=True,
        supports_inventory=False,
        supports_margins=False,
        row_summary=summary,
        checksum=combined_checksum,
        status="ready",
    )
    return summary
