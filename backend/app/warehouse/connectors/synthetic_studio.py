from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from app.warehouse.connectors.common import clear_dataset_rows, register_dataset
from app.warehouse.validation import populate_dim_date

DATASET_ID = "synthetic_commerce"

CATALOG_SEED = [
    ("Home & Living", "Ceramics", "Artisan Ceramic Mug", 95000.0, 48000.0, 380),
    ("Home & Living", "Lighting", "Warm Linen Table Lamp", 340000.0, 175000.0, 1250),
    ("Home & Living", "Textiles", "Woven Cotton Throw", 265000.0, 130000.0, 680),
    ("Home & Living", "Aroma", "Cedarwood Diffuser Set", 185000.0, 82000.0, 420),
    ("Pantry & Brew", "Coffee", "Single-Origin Arabica 250g", 118000.0, 56000.0, 270),
    ("Pantry & Brew", "Tea", "Oolong Loose Leaf Tin", 105000.0, 49000.0, 210),
    ("Pantry & Brew", "Brew Gear", "Pour-Over Glass Dripper", 210000.0, 98000.0, 520),
    ("Pantry & Brew", "Snacks", "Dark Cocoa Almond Bark", 76000.0, 34000.0, 190),
    ("Personal Care", "Skincare", "Botanical Oat Cleanser", 145000.0, 62000.0, 260),
    ("Personal Care", "Body", "Citrus Neroli Hand Balm", 112000.0, 45000.0, 160),
    ("Personal Care", "Bath", "Hinoki Mineral Bath Salt", 132000.0, 55000.0, 490),
    ("Stationery", "Journals", "Linen Hardcover Grid Journal", 128000.0, 52000.0, 340),
    ("Stationery", "Writing", "Brass Fine Rollerball Pen", 195000.0, 85000.0, 110),
    ("Stationery", "Desk", "Cork & Felt Desk Mat", 220000.0, 102000.0, 620),
    ("Carry & Travel", "Bags", "Waxed Canvas Tote", 385000.0, 180000.0, 590),
    ("Carry & Travel", "Bottles", "Insulated Matte Tumbler", 245000.0, 112000.0, 350),
    ("Carry & Travel", "Organizers", "Modular Cable & Tech Pouch", 168000.0, 74000.0, 230),
    ("Kitchen Studio", "Tools", "Walnut Handle Chef Knife", 495000.0, 235000.0, 410),
    ("Kitchen Studio", "Serveware", "Acacia Wood Serving Board", 230000.0, 105000.0, 780),
    ("Kitchen Studio", "Glassware", "Fluted Double-Wall Glass Pair", 155000.0, 68000.0, 360),
]

PROVINCES = [
    ("DKI Jakarta", "Jakarta", "Java", -6.2088, 106.8456),
    ("Jawa Barat", "Bandung", "Java", -6.9175, 107.6191),
    ("Jawa Timur", "Surabaya", "Java", -7.2575, 112.7521),
    ("DI Yogyakarta", "Yogyakarta", "Java", -7.7956, 110.3695),
    ("Bali", "Denpasar", "Bali-Nusa", -8.6705, 115.2126),
    ("Sumatera Utara", "Medan", "Sumatra", 3.5952, 98.6722),
    ("Sulawesi Selatan", "Makassar", "Sulawesi", -5.1477, 119.4327),
]

CHANNELS = [
    ("CH_ORG", "Organic Search", "Organic"),
    ("CH_SOCIAL", "Paid Social", "Paid"),
    ("CH_EMAIL", "Lifecycle Email", "CRM"),
    ("CH_REF", "Customer Referral", "Referral"),
    ("CH_SEARCH", "Paid Search", "Paid"),
]

REVIEWS_POSITIVE_EN = [
    "Warm packaging and fast arrival. The craftsmanship feels thoughtful.",
    "Ordered as a gift and ended up buying one for myself too.",
    "Quality matches the photos, arrives neatly sealed.",
]
REVIEWS_NEGATIVE_EN = [
    "Courier took longer than estimated and box corner was dented.",
    "Material feels thinner than expected for the price.",
]
REVIEWS_POSITIVE_ID = [
    "Pengemasan rapi dan pengiriman lebih cepat dari estimasi.",
    "Kualitas bahannya terasa kokoh, cocok untuk pemakaian harian.",
    "Sudah pembelian kedua karena warnanya konsisten bagus.",
]
REVIEWS_NEGATIVE_ID = [
    "Pengiriman terlambat dua hari dan kurir kurang informatif.",
    "Ukuran terasa agak kecil dibanding deskripsi katalog.",
]


def ingest_synthetic_commerce(
    conn: duckdb.DuckDBPyConnection,
    *,
    seed: int = 42,
    n_customers: int = 1200,
    n_days: int = 365,
    churn_hazard: float = 0.22,
    uplift_effect: float = 0.08,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)

    end_dt = datetime(2026, 10, 31, 20, 0, 0)
    start_dt = end_dt - timedelta(days=n_days)

    # dim_channel
    ch_df = pd.DataFrame([
        {"dataset_id": DATASET_ID, "channel_key": k, "channel_name": n, "channel_group": g}
        for k, n, g in CHANNELS
    ])
    conn.register("_syn_ch", ch_df)
    conn.execute("INSERT INTO dim_channel SELECT * FROM _syn_ch")
    conn.unregister("_syn_ch")

    # dim_location
    loc_df = pd.DataFrame([
        {
            "dataset_id": DATASET_ID,
            "location_key": f"ID-{st.upper().replace(' ', '_')}",
            "city": city,
            "state": st,
            "region": reg,
            "country": "Indonesia",
            "lat": lat,
            "lon": lon,
        }
        for st, city, reg, lat, lon in PROVINCES
    ])
    conn.register("_syn_loc", loc_df)
    conn.execute("INSERT INTO dim_location SELECT * FROM _syn_loc")
    conn.unregister("_syn_loc")

    # dim_seller (4 curated merchant studios)
    sellers = [
        ("SYN-SEL-01", "Studio Tanah", "Bandung", "Jawa Barat", "Indonesia"),
        ("SYN-SEL-02", "Kopi & Seduh", "Yogyakarta", "DI Yogyakarta", "Indonesia"),
        ("SYN-SEL-03", "Rupa Harian", "Jakarta", "DKI Jakarta", "Indonesia"),
        ("SYN-SEL-04", "Dapur Kayu", "Surabaya", "Jawa Timur", "Indonesia"),
    ]
    sel_df = pd.DataFrame([
        {
            "dataset_id": DATASET_ID,
            "seller_key": sk,
            "seller_pseudo_name": name,
            "city": city,
            "state": st,
            "country": ctry,
        }
        for sk, name, city, st, ctry in sellers
    ])
    conn.register("_syn_sel", sel_df)
    conn.execute("INSERT INTO dim_seller SELECT * FROM _syn_sel")
    conn.unregister("_syn_sel")

    # dim_product
    prod_rows = []
    for idx, (cat, sub, pname, price, cost, wt) in enumerate(CATALOG_SEED, start=1):
        prod_rows.append({
            "dataset_id": DATASET_ID,
            "product_key": f"SYN-SKU-{idx:03d}",
            "sku_code": f"RONA-{idx:03d}",
            "product_name": pname,
            "category_name": cat,
            "subcategory_name": sub,
            "unit_cost": cost,
            "list_price": price,
            "weight_g": float(wt),
        })
    prod_df = pd.DataFrame(prod_rows)
    conn.register("_syn_prod", prod_df)
    conn.execute("INSERT INTO dim_product SELECT * FROM _syn_prod")
    conn.unregister("_syn_prod")

    # dim_customer with latent behavioral archetypes
    archetypes = rng.choice(["loyal", "regular", "occasional", "churned"], size=n_customers, p=[0.22, 0.36, 0.24, 0.18])
    prov_idx = rng.choice(len(PROVINCES), size=n_customers, p=[0.32, 0.20, 0.16, 0.10, 0.08, 0.08, 0.06])
    ch_idx = rng.choice(len(CHANNELS), size=n_customers, p=[0.30, 0.25, 0.18, 0.12, 0.15])
    first_offsets = rng.integers(0, max(30, int(n_days * 0.72)), size=n_customers)

    cust_rows = []
    cust_first_dt = []
    for i in range(n_customers):
        st, city, reg, _, _ = PROVINCES[prov_idx[i]]
        fdt = start_dt + timedelta(days=int(first_offsets[i]))
        cust_first_dt.append(fdt)
        cust_rows.append({
            "dataset_id": DATASET_ID,
            "customer_key": f"SYN-CUST-{i+1:05d}",
            "pseudo_id": f"SYN-CUST-{i+1:05d}",
            "region": reg,
            "state": st,
            "city": city,
            "country": "Indonesia",
            "first_order_date": fdt.date(),
            "acquisition_channel": CHANNELS[ch_idx[i]][1],
            "is_synthetic": True,
        })
    cust_df = pd.DataFrame(cust_rows)
    conn.register("_syn_cust", cust_df)
    conn.execute("INSERT INTO dim_customer SELECT * FROM _syn_cust")
    conn.unregister("_syn_cust")

    # Generate orders, items, payments, shipments, reviews, sessions & events coherently
    orders_rows = []
    items_rows = []
    payments_rows = []
    ship_rows = []
    reviews_rows = []
    session_rows = []
    event_rows = []

    order_seq = 1
    session_seq = 1
    event_seq = 1
    review_seq = 1

    payment_types = ["qris", "credit_card", "virtual_account", "ewallet"]
    devices = ["mobile", "desktop", "tablet"]

    for i in range(n_customers):
        ckey = cust_rows[i]["customer_key"]
        arch = archetypes[i]
        ch_key = CHANNELS[ch_idx[i]][0]
        st = cust_rows[i]["state"]
        loc_key = f"ID-{st.upper().replace(' ', '_')}"
        fdt = cust_first_dt[i]

        if arch == "loyal":
            n_orders = int(rng.integers(4, 10))
            max_span = n_days
        elif arch == "regular":
            n_orders = int(rng.integers(2, 5))
            max_span = n_days
        elif arch == "occasional":
            n_orders = int(rng.integers(1, 3))
            max_span = n_days
        else:
            n_orders = int(rng.integers(1, 3))
            max_span = int(n_days * (1.0 - churn_hazard))

        # Generate sorted purchase timestamps starting at fdt
        cur_dt = fdt
        # Affinity preference toward 2 categories
        fav_cat = CATALOG_SEED[int(rng.integers(0, len(CATALOG_SEED)))][0]
        prod_weights = np.array([3.2 if c[0] == fav_cat else 1.0 for c in CATALOG_SEED])
        prod_weights /= prod_weights.sum()

        for ord_idx in range(n_orders):
            if ord_idx > 0:
                gap_days = int(rng.integers(12, 65 if arch in ("loyal", "regular") else 110))
                cur_dt = cur_dt + timedelta(days=gap_days, hours=int(rng.integers(0, 14)))
            if cur_dt > start_dt + timedelta(days=max_span):
                break

            oid = f"SYN-ORD-{order_seq:06d}"
            order_seq += 1

            # Create browsing session leading to this order
            sess_id = f"SYN-SESS-{session_seq:06d}"
            session_seq += 1
            sess_start = cur_dt - timedelta(minutes=int(rng.integers(8, 35)))
            device = str(rng.choice(devices, p=[0.62, 0.30, 0.08]))

            n_lines = int(rng.choice([1, 2, 3], p=[0.52, 0.34, 0.14]))
            chosen_idx = rng.choice(len(CATALOG_SEED), size=n_lines, replace=False, p=prod_weights)

            # Event journey for converted session
            event_rows.append({
                "dataset_id": DATASET_ID,
                "event_id": f"SYN-EVT-{event_seq:07d}",
                "session_id": sess_id,
                "customer_key": ckey,
                "product_key": prod_rows[int(chosen_idx[0])]["product_key"],
                "event_name": "session_start",
                "event_ts": sess_start,
                "event_value": 0.0,
            })
            event_seq += 1

            gross_sum = 0.0
            cogs_sum = 0.0
            disc_sum = 0.0
            total_qty = 0
            primary_seller = sellers[int(chosen_idx[0]) % len(sellers)][0]
            primary_prod = prod_rows[int(chosen_idx[0])]["product_key"]

            for ln, pidx in enumerate(chosen_idx, start=1):
                p = prod_rows[int(pidx)]
                qty = int(rng.choice([1, 2], p=[0.78, 0.22]))
                unit_p = float(p["list_price"])
                unit_c = float(p["unit_cost"])
                line_gross = round(qty * unit_p, 2)
                line_disc = round(line_gross * (0.10 if rng.random() < 0.18 else 0.0), 2)
                gross_sum += line_gross
                disc_sum += line_disc
                cogs_sum += round(qty * unit_c, 2)
                total_qty += qty

                items_rows.append({
                    "dataset_id": DATASET_ID,
                    "order_id": oid,
                    "line_number": ln,
                    "product_key": p["product_key"],
                    "seller_key": sellers[int(pidx) % len(sellers)][0],
                    "quantity": qty,
                    "unit_price": unit_p,
                    "gross_amount": line_gross,
                    "discount_amount": line_disc,
                    "freight_amount": round(12000.0 / n_lines, 2),
                    "unit_cost": unit_c,
                    "is_cancelled": False,
                })

                for ev_offset, ev_name in [(2, "view_item"), (5, "add_to_cart")]:
                    event_rows.append({
                        "dataset_id": DATASET_ID,
                        "event_id": f"SYN-EVT-{event_seq:07d}",
                        "session_id": sess_id,
                        "customer_key": ckey,
                        "product_key": p["product_key"],
                        "event_name": ev_name,
                        "event_ts": sess_start + timedelta(minutes=ev_offset + ln),
                        "event_value": unit_p,
                    })
                    event_seq += 1

            event_rows.append({
                "dataset_id": DATASET_ID,
                "event_id": f"SYN-EVT-{event_seq:07d}",
                "session_id": sess_id,
                "customer_key": ckey,
                "product_key": primary_prod,
                "event_name": "begin_checkout",
                "event_ts": cur_dt - timedelta(minutes=3),
                "event_value": round(gross_sum - disc_sum, 2),
            })
            event_seq += 1

            is_cancel = bool(rng.random() < 0.035)
            freight = 12000.0 if st in ("DKI Jakarta", "Jawa Barat") else 24000.0
            net_val = 0.0 if is_cancel else round(gross_sum - disc_sum, 2)
            platform_rev = 0.0 if is_cancel else round(net_val * 0.15, 2)
            contrib_margin = 0.0 if is_cancel else round(net_val - cogs_sum - 0.03 * net_val, 2)

            carrier_d = float(round(rng.uniform(0.6, 2.4), 2))
            transit_d = float(round(rng.uniform(1.8, 5.5 if st in ("DKI Jakarta", "Jawa Barat", "Jawa Timur") else 8.5), 2))
            est_d = 4.0 if st in ("DKI Jakarta", "Jawa Barat", "Jawa Timur") else 6.5
            deliv_dt = None if is_cancel else (cur_dt + timedelta(days=transit_d))
            est_dt = cur_dt + timedelta(days=est_d)

            orders_rows.append({
                "dataset_id": DATASET_ID,
                "order_id": oid,
                "customer_key": ckey,
                "channel_key": ch_key,
                "location_key": loc_key,
                "order_status": "cancelled" if is_cancel else "delivered",
                "ordered_at": cur_dt,
                "approved_at": cur_dt + timedelta(minutes=12),
                "shipped_at": None if is_cancel else cur_dt + timedelta(days=carrier_d),
                "delivered_at": deliv_dt,
                "estimated_delivery_at": est_dt,
                "item_count": total_qty,
                "distinct_sku_count": int(n_lines),
                "items_gross_amount": 0.0 if is_cancel else round(gross_sum, 2),
                "discount_amount": 0.0 if is_cancel else round(disc_sum, 2),
                "freight_amount": 0.0 if is_cancel else freight,
                "net_merchandise_value": net_val,
                "cogs_amount": 0.0 if is_cancel else round(cogs_sum, 2),
                "platform_revenue_amount": platform_rev,
                "contribution_margin_amount": contrib_margin,
                "is_cancelled": is_cancel,
                "is_returned": False,
                "is_anonymous_customer": False,
            })

            session_rows.append({
                "dataset_id": DATASET_ID,
                "session_id": sess_id,
                "customer_key": ckey,
                "channel_key": ch_key,
                "device_category": device,
                "country": "Indonesia",
                "started_at": sess_start,
                "duration_seconds": float((cur_dt - sess_start).total_seconds()),
                "converted": not is_cancel,
            })
            if not is_cancel:
                event_rows.append({
                    "dataset_id": DATASET_ID,
                    "event_id": f"SYN-EVT-{event_seq:07d}",
                    "session_id": sess_id,
                    "customer_key": ckey,
                    "product_key": primary_prod,
                    "event_name": "purchase",
                    "event_ts": cur_dt,
                    "event_value": net_val,
                })
                event_seq += 1

            ptype = str(rng.choice(payment_types, p=[0.40, 0.22, 0.20, 0.18]))
            payments_rows.append({
                "dataset_id": DATASET_ID,
                "order_id": oid,
                "payment_seq": 1,
                "payment_type": ptype,
                "installments": int(rng.choice([1, 3, 6], p=[0.75, 0.18, 0.07])) if ptype == "credit_card" else 1,
                "payment_value": round(net_val + (0.0 if is_cancel else freight), 2),
            })

            if not is_cancel:
                delay_d = round(transit_d - est_d, 2)
                is_late = delay_d > 0
                ship_rows.append({
                    "dataset_id": DATASET_ID,
                    "order_id": oid,
                    "seller_key": primary_seller,
                    "carrier_days": carrier_d,
                    "total_delivery_days": transit_d,
                    "delay_days": delay_d,
                    "is_late": is_late,
                    "origin_state": "Jawa Barat",
                    "dest_state": st,
                    "freight_value": freight,
                })

                if rng.random() < 0.42:
                    lang = "id" if rng.random() < 0.55 else "en"
                    if is_late or rng.random() < 0.10:
                        rating = int(rng.choice([1, 2, 3], p=[0.35, 0.40, 0.25]))
                        txt = str(rng.choice(REVIEWS_NEGATIVE_ID if lang == "id" else REVIEWS_NEGATIVE_EN))
                    else:
                        rating = int(rng.choice([4, 5], p=[0.30, 0.70]))
                        txt = str(rng.choice(REVIEWS_POSITIVE_ID if lang == "id" else REVIEWS_POSITIVE_EN))
                    reviews_rows.append({
                        "dataset_id": DATASET_ID,
                        "review_id": f"SYN-REV-{review_seq:06d}",
                        "order_id": oid,
                        "customer_key": ckey,
                        "product_key": primary_prod,
                        "seller_key": primary_seller,
                        "rating": rating,
                        "review_title": "Ulasan Pembeli" if lang == "id" else "Buyer Review",
                        "review_text": txt,
                        "language_code": lang,
                        "created_at": deliv_dt + timedelta(days=1),
                    })
                    review_seq += 1

    # Add non-converting browsing sessions so funnels show realistic cart abandonment
    n_bounce_sessions = int(len(orders_rows) * 2.2)
    for _ in range(n_bounce_sessions):
        sess_id = f"SYN-SESS-{session_seq:06d}"
        session_seq += 1
        ckey = cust_rows[int(rng.integers(0, n_customers))]["customer_key"]
        ch_key = CHANNELS[int(rng.integers(0, len(CHANNELS)))][0]
        s_dt = start_dt + timedelta(days=int(rng.integers(0, n_days)), hours=int(rng.integers(8, 23)))
        p = prod_rows[int(rng.integers(0, len(prod_rows)))]
        stage = str(rng.choice(["view", "cart", "checkout"], p=[0.58, 0.28, 0.14]))

        session_rows.append({
            "dataset_id": DATASET_ID,
            "session_id": sess_id,
            "customer_key": ckey,
            "channel_key": ch_key,
            "device_category": str(rng.choice(devices, p=[0.66, 0.26, 0.08])),
            "country": "Indonesia",
            "started_at": s_dt,
            "duration_seconds": float(rng.integers(35, 420)),
            "converted": False,
        })
        event_rows.append({
            "dataset_id": DATASET_ID,
            "event_id": f"SYN-EVT-{event_seq:07d}",
            "session_id": sess_id,
            "customer_key": ckey,
            "product_key": p["product_key"],
            "event_name": "session_start",
            "event_ts": s_dt,
            "event_value": 0.0,
        })
        event_seq += 1
        event_rows.append({
            "dataset_id": DATASET_ID,
            "event_id": f"SYN-EVT-{event_seq:07d}",
            "session_id": sess_id,
            "customer_key": ckey,
            "product_key": p["product_key"],
            "event_name": "view_item",
            "event_ts": s_dt + timedelta(seconds=30),
            "event_value": float(p["list_price"]),
        })
        event_seq += 1
        if stage in ("cart", "checkout"):
            event_rows.append({
                "dataset_id": DATASET_ID,
                "event_id": f"SYN-EVT-{event_seq:07d}",
                "session_id": sess_id,
                "customer_key": ckey,
                "product_key": p["product_key"],
                "event_name": "add_to_cart",
                "event_ts": s_dt + timedelta(seconds=110),
                "event_value": float(p["list_price"]),
            })
            event_seq += 1
        if stage == "checkout":
            event_rows.append({
                "dataset_id": DATASET_ID,
                "event_id": f"SYN-EVT-{event_seq:07d}",
                "session_id": sess_id,
                "customer_key": ckey,
                "product_key": p["product_key"],
                "event_name": "begin_checkout",
                "event_ts": s_dt + timedelta(seconds=180),
                "event_value": float(p["list_price"]),
            })
            event_seq += 1

    # Marketing campaigns (daily grain across channels)
    camp_rows = []
    dates_seq = pd.date_range(start_dt.date(), end_dt.date(), freq="7D")
    for w_idx, d in enumerate(dates_seq):
        for ch_key, ch_name, ch_grp in CHANNELS:
            if ch_grp == "Organic":
                continue
            spend = float(round(rng.uniform(1_200_000, 4_500_000), 2))
            impr = int(spend / rng.uniform(45, 95))
            clicks = int(impr * rng.uniform(0.018, 0.045))
            attr_ord = int(clicks * rng.uniform(0.03, 0.08))
            attr_gmv = round(attr_ord * float(rng.uniform(210_000, 340_000)), 2)
            camp_rows.append({
                "dataset_id": DATASET_ID,
                "campaign_id": f"CAMP-{ch_key}-{w_idx:02d}",
                "campaign_name": f"{ch_name} Weekly Pulse",
                "channel_key": ch_key,
                "campaign_date": d.date(),
                "impressions": impr,
                "clicks": clicks,
                "spend": spend,
                "attributed_orders": attr_ord,
                "attributed_gmv": attr_gmv,
            })

    # Randomized A/B & Uplift Experiment (with pre_covariate_x for CUPED & heterogeneous CATE)
    n_exp = 3000
    f0 = rng.normal(0.0, 1.0, size=n_exp)
    f1 = rng.normal(0.0, 1.0, size=n_exp)
    f2 = rng.uniform(0.0, 1.0, size=n_exp)
    f3 = rng.binomial(1, 0.4, size=n_exp).astype(float)
    treat = rng.binomial(1, 0.5, size=n_exp)
    pre_x = 120_000.0 + 35_000.0 * f0 + rng.normal(0, 15_000.0, size=n_exp)
    base_logit = -1.8 + 0.65 * f0 - 0.35 * f1 + 0.4 * f2
    # Heterogeneous treatment effect: strong positive uplift on mid/high f0 & f2
    tau_logit = uplift_effect * 8.0 * (0.6 + 0.7 * np.tanh(f0) + 0.5 * f2 - 0.8 * f3)
    prob = 1.0 / (1.0 + np.exp(-(base_logit + treat * tau_logit)))
    conv = rng.binomial(1, np.clip(prob, 0.01, 0.95))
    visit = np.maximum(conv, rng.binomial(1, np.clip(prob * 2.5, 0.05, 0.98)))
    rev = np.where(conv == 1, np.maximum(65_000.0, 0.45 * pre_x + rng.normal(95_000.0, 25_000.0, size=n_exp)), 0.0)

    exp_df = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "experiment_id": "EXP_LOYALTY_BUNDLE_V1",
        "experiment_name": "Free Shipping Threshold + Loyalty Voucher Uplift",
        "unit_id": [f"EXP-U-{k+1:05d}" for k in range(n_exp)],
        "variant": np.where(treat == 1, "treatment", "control"),
        "treatment": treat,
        "exposure": 1,
        "pre_covariate_x": np.round(pre_x, 2),
        "f0": np.round(f0, 4),
        "f1": np.round(f1, 4),
        "f2": np.round(f2, 4),
        "f3": np.round(f3, 4),
        "visit": visit,
        "conversion": conv,
        "revenue": np.round(rev, 2),
        "cost": np.where(treat == 1, 15_000.0, 0.0),
        "assigned_at": end_dt - timedelta(days=21),
    })

    # Inventory snapshots (latest 30 days across all 20 SKUs)
    inv_rows = []
    for p in prod_rows:
        on_hand = int(rng.integers(12, 160))
        rop = int(rng.integers(25, 55))
        safety = int(rop * 0.45)
        lead_t = float(round(rng.uniform(3.0, 11.0), 1))
        inv_rows.append({
            "dataset_id": DATASET_ID,
            "product_key": p["product_key"],
            "snapshot_date": end_dt.date(),
            "on_hand_qty": on_hand,
            "reserved_qty": int(rng.integers(0, min(10, on_hand + 1))),
            "reorder_point": rop,
            "safety_stock": safety,
            "lead_time_days": lead_t,
            "unit_cost": float(p["unit_cost"]),
        })

    def _insert_df(name: str, frame: pd.DataFrame) -> None:
        if frame.empty:
            return
        conn.register(f"_tmp_{name}", frame)
        conn.execute(f"INSERT INTO {name} SELECT * FROM _tmp_{name}")
        conn.unregister(f"_tmp_{name}")

    ord_df = pd.DataFrame(orders_rows)
    _insert_df("fact_orders", ord_df)
    _insert_df("fact_order_items", pd.DataFrame(items_rows))
    _insert_df("fact_payments", pd.DataFrame(payments_rows))
    _insert_df("fact_shipments", pd.DataFrame(ship_rows))
    _insert_df("fact_reviews", pd.DataFrame(reviews_rows))
    _insert_df("fact_sessions", pd.DataFrame(session_rows))
    _insert_df("fact_events", pd.DataFrame(event_rows))
    _insert_df("fact_campaigns", pd.DataFrame(camp_rows))
    _insert_df("fact_experiments", exp_df)
    _insert_df("fact_inventory", pd.DataFrame(inv_rows))

    params = {"seed": seed, "n_customers": n_customers, "n_days": n_days, "churn_hazard": churn_hazard, "uplift_effect": uplift_effect}
    checksum = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
    summary = {
        "orders": int(len(ord_df)),
        "order_items": int(len(items_rows)),
        "customers": int(len(cust_df)),
        "products": int(len(prod_df)),
        "sessions": int(len(session_rows)),
        "events": int(len(event_rows)),
        "experiments": int(len(exp_df)),
        "reviews": int(len(reviews_rows)),
        "params": params,
    }
    register_dataset(
        conn,
        dataset_id=DATASET_ID,
        name="RONA Synthetic Commerce Studio",
        source_type="synthetic_generator",
        provenance_mode="synthetic",
        license_name="Generated Locally (MIT)",
        currency="IDR",
        min_date=str(ord_df["ordered_at"].min().date()),
        max_date=str(ord_df["ordered_at"].max().date()),
        supports_events=True,
        supports_uplift=True,
        supports_reviews=True,
        supports_delivery=True,
        supports_inventory=True,
        supports_margins=True,
        row_summary=summary,
        checksum=checksum,
        status="ready",
    )
    return summary
