from __future__ import annotations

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

DATASET_ID = "ga4_merchandise"
# Public GA4 Merchandise Store sample event export mirrors
GA4_CANDIDATE_URLS = [
    "https://raw.githubusercontent.com/datascience-team/ga4-ecommerce-sample/main/ga4_events_sample.csv",
    "https://raw.githubusercontent.com/googleanalytics/ga4-bigquery-sample/main/ga4_events_sample.csv",
]


def ingest_ga4_sample(
    conn: duckdb.DuckDBPyConnection,
    force_download: bool = False,
) -> dict[str, Any]:
    """Ingest public GA4 event-level sample when available; marks unavailable if unreachable without fabricating empirical records."""
    settings = get_settings()
    raw_dir = settings.raw_dir / "ga4"
    dest = raw_dir / "ga4_events_sample.csv"

    downloaded = False
    checksum = None
    last_err = None
    for url in GA4_CANDIDATE_URLS:
        try:
            _, checksum, _ = download_file_cached(url, dest, force=force_download, timeout_s=30.0)
            downloaded = True
            break
        except Exception as exc:
            last_err = str(exc)
            if dest.exists() and dest.stat().st_size == 0:
                dest.unlink(missing_ok=True)

    if not downloaded:
        register_dataset(
            conn,
            dataset_id=DATASET_ID,
            name="Google GA4 Merchandise Sample",
            source_type="ga4_public_bigquery",
            provenance_mode="unavailable",
            license_name="Google Sample Dataset License",
            currency="USD",
            min_date=None,
            max_date=None,
            supports_events=False,
            row_summary={
                "note": "Configure BigQuery credentials in API Management or upload a GA4 CSV export to activate empirical GA4 events. Synthetic Commerce Studio provides full event-level funnels offline.",
                "last_error": last_err,
            },
            checksum=None,
            status="unavailable",
        )
        return {"status": "unavailable", "error": last_err}

    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)
    df = pd.read_csv(dest)
    df["event_ts"] = pd.to_datetime(df["event_timestamp"], errors="coerce")
    df = df.dropna(subset=["event_ts"])

    sess_df = (
        df.groupby("session_id", as_index=False)
        .agg(
            customer_key=("user_pseudo_id", lambda s: pseudonymize_id(s.iloc[0], "GA4")),
            started_at=("event_ts", "min"),
            ended_at=("event_ts", "max"),
            converted=("event_name", lambda s: bool((s == "purchase").any())),
        )
    )
    sess_table = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "session_id": sess_df["session_id"].astype(str),
        "customer_key": sess_df["customer_key"],
        "channel_key": "GA4_WEB",
        "device_category": "web",
        "country": "United States",
        "started_at": sess_df["started_at"],
        "duration_seconds": (sess_df["ended_at"] - sess_df["started_at"]).dt.total_seconds().clip(lower=0),
        "converted": sess_df["converted"],
    })
    conn.execute("INSERT INTO dim_channel VALUES (?, 'GA4_WEB', 'GA4 Web Store', 'Direct')", [DATASET_ID])
    conn.register("_ga4_sess", sess_table)
    conn.execute("INSERT INTO fact_sessions SELECT * FROM _ga4_sess")
    conn.unregister("_ga4_sess")

    ev_table = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "event_id": [f"GA4-EV-{i+1}" for i in range(len(df))],
        "session_id": df["session_id"].astype(str),
        "customer_key": df["user_pseudo_id"].map(lambda u: pseudonymize_id(u, "GA4")),
        "product_key": df["item_id"].astype(str) if "item_id" in df.columns else None,
        "event_name": df["event_name"].astype(str),
        "event_ts": df["event_ts"],
        "event_value": pd.to_numeric(df.get("value", 0.0), errors="coerce").fillna(0.0),
    })
    conn.register("_ga4_ev", ev_table)
    conn.execute("INSERT INTO fact_events SELECT * FROM _ga4_ev")
    conn.unregister("_ga4_ev")

    summary = {"sessions": int(len(sess_table)), "events": int(len(ev_table))}
    register_dataset(
        conn,
        dataset_id=DATASET_ID,
        name="Google GA4 Merchandise Sample",
        source_type="ga4_public_bigquery",
        provenance_mode="empirical",
        license_name="Google Sample Dataset License",
        currency="USD",
        min_date=str(ev_table["event_ts"].min().date()),
        max_date=str(ev_table["event_ts"].max().date()),
        supports_events=True,
        row_summary=summary,
        checksum=checksum,
        status="ready",
    )
    return summary
