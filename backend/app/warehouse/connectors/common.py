from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import httpx


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download_file_cached(
    url: str,
    dest: Path,
    force: bool = False,
    timeout_s: float = 120.0,
) -> tuple[Path, str, bool]:
    """Download a file unless already cached locally. Returns (path, sha256, downloaded_now)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        return dest, sha256_file(dest), False

    tmp_path = dest.with_suffix(dest.suffix + ".part")
    headers = {"User-Agent": "RONA-Intelligence-Platform/0.1 (Open-Source Data Ingestion)"}
    with httpx.Client(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
        with client.stream("GET", url) as resp:
            resp.raise_for_status()
            with tmp_path.open("wb") as out:
                for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                    out.write(chunk)
    tmp_path.replace(dest)
    return dest, sha256_file(dest), True


def clear_dataset_rows(conn: duckdb.DuckDBPyConnection, dataset_id: str) -> None:
    tables = [
        "fact_inventory",
        "fact_experiments",
        "fact_campaigns",
        "fact_events",
        "fact_sessions",
        "fact_reviews",
        "fact_shipments",
        "fact_payments",
        "fact_order_items",
        "fact_orders",
        "dim_channel",
        "dim_location",
        "dim_seller",
        "dim_product",
        "dim_customer",
    ]
    for tbl in tables:
        conn.execute(f"DELETE FROM {tbl} WHERE dataset_id = ?", [dataset_id])


def register_dataset(
    conn: duckdb.DuckDBPyConnection,
    *,
    dataset_id: str,
    name: str,
    source_type: str,
    provenance_mode: str,
    license_name: str,
    currency: str | None,
    min_date: str | None,
    max_date: str | None,
    supports_events: bool = False,
    supports_uplift: bool = False,
    supports_reviews: bool = False,
    supports_delivery: bool = False,
    supports_inventory: bool = False,
    supports_margins: bool = False,
    row_summary: dict[str, Any] | None = None,
    checksum: str | None = None,
    status: str = "ready",
) -> None:
    now_iso = datetime.now(timezone.utc).replace(tzinfo=None)
    conn.execute("DELETE FROM dim_dataset WHERE dataset_id = ?", [dataset_id])
    conn.execute(
        """
        INSERT INTO dim_dataset (
            dataset_id, name, source_type, provenance_mode, license, currency,
            min_date, max_date, supports_events, supports_uplift, supports_reviews,
            supports_delivery, supports_inventory, supports_margins,
            row_summary_json, synced_at, checksum, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            dataset_id,
            name,
            source_type,
            provenance_mode,
            license_name,
            currency,
            min_date,
            max_date,
            supports_events,
            supports_uplift,
            supports_reviews,
            supports_delivery,
            supports_inventory,
            supports_margins,
            json.dumps(row_summary or {}),
            now_iso,
            checksum,
            status,
        ],
    )
