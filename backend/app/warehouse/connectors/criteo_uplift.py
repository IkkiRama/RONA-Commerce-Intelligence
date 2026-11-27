from __future__ import annotations

import zlib
from pathlib import Path
from typing import Any

import duckdb
import httpx
import numpy as np
import pandas as pd

from app.config import get_settings
from app.warehouse.connectors.common import (
    clear_dataset_rows,
    register_dataset,
    sha256_file,
)
from app.warehouse.security import pseudonymize_id
from app.warehouse.validation import populate_dim_date

DATASET_ID = "criteo_uplift"
CRITEO_CANDIDATE_URLS = [
    "https://go.criteo.net/criteo-research-uplift-v2.1.csv.gz",
    "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-uplift-v2.1.csv.gz",
]


def _stream_gzip_head_csv(url: str, dest_csv: Path, max_rows: int = 25000, timeout_s: float = 45.0) -> str:
    """Stream only the first max_rows from a large remote .csv.gz archive without downloading 300MB."""
    dest_csv.parent.mkdir(parents=True, exist_ok=True)
    tmp_csv = dest_csv.with_suffix(".csv.part")
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    headers = {"User-Agent": "RONA-Intelligence-Platform/0.1"}

    lines_written = 0
    buf = b""
    with httpx.Client(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
        with client.stream("GET", url) as resp:
            resp.raise_for_status()
            with tmp_csv.open("wb") as out:
                for chunk in resp.iter_bytes(chunk_size=65536):
                    buf += dec.decompress(chunk)
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        out.write(line + b"\n")
                        lines_written += 1
                        if lines_written >= max_rows + 1:
                            break
                    if lines_written >= max_rows + 1:
                        break
    if lines_written < 100:
        tmp_csv.unlink(missing_ok=True)
        raise ValueError(f"Insufficient rows streamed from {url}")
    tmp_csv.replace(dest_csv)
    return sha256_file(dest_csv)


def ingest_criteo_uplift(
    conn: duckdb.DuckDBPyConnection,
    force_download: bool = False,
    max_rows: int = 25000,
) -> dict[str, Any]:
    settings = get_settings()
    raw_dir = settings.raw_dir / "criteo"
    dest_csv = raw_dir / "criteo_sample_25k.csv"

    checksum = None
    used_url = None
    last_err = None
    if dest_csv.exists() and dest_csv.stat().st_size > 0 and not force_download:
        checksum = sha256_file(dest_csv)
        used_url = "local_cache"
    else:
        for url in CRITEO_CANDIDATE_URLS:
            try:
                checksum = _stream_gzip_head_csv(url, dest_csv, max_rows=max_rows)
                used_url = url
                break
            except Exception as exc:
                last_err = str(exc)

    if not checksum:
        register_dataset(
            conn,
            dataset_id=DATASET_ID,
            name="Criteo Uplift Prediction Sample",
            source_type="criteo_public",
            provenance_mode="unavailable",
            license_name="Criteo Research License",
            currency=None,
            min_date=None,
            max_date=None,
            supports_uplift=False,
            row_summary={"error": last_err or "Mirror unreachable"},
            checksum=None,
            status="unavailable",
        )
        return {"status": "unavailable", "error": last_err}

    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)

    df = pd.read_csv(dest_csv, nrows=max_rows)
    df.columns = [c.strip().lower() for c in df.columns]

    n = len(df)
    exp_df = pd.DataFrame({
        "dataset_id": DATASET_ID,
        "experiment_id": "CRITEO_UPLIFT_V2",
        "experiment_name": "Criteo Randomized Ad-Exposure Uplift",
        "unit_id": [pseudonymize_id(f"criteo-{i}", "CRIT") for i in range(n)],
        "variant": np.where(df["treatment"].astype(int) == 1, "treatment", "control"),
        "treatment": df["treatment"].astype(int),
        "exposure": df["exposure"].astype(int) if "exposure" in df.columns else 1,
        "pre_covariate_x": df["f0"].astype(float) if "f0" in df.columns else 0.0,
        "f0": df["f0"].astype(float) if "f0" in df.columns else 0.0,
        "f1": df["f1"].astype(float) if "f1" in df.columns else 0.0,
        "f2": df["f2"].astype(float) if "f2" in df.columns else 0.0,
        "f3": df["f3"].astype(float) if "f3" in df.columns else 0.0,
        "visit": df["visit"].astype(int) if "visit" in df.columns else 0,
        "conversion": df["conversion"].astype(int),
        "revenue": df["conversion"].astype(float) * 1.0,
        "cost": 0.0,
        "assigned_at": pd.Timestamp("2018-01-01"),
    })
    conn.register("_crit_exp", exp_df)
    conn.execute("INSERT INTO fact_experiments SELECT * FROM _crit_exp")
    conn.unregister("_crit_exp")

    summary = {
        "observations": int(n),
        "treatment_rate": round(float(exp_df["treatment"].mean()), 4),
        "conversion_rate": round(float(exp_df["conversion"].mean()), 5),
        "source_url": used_url,
    }
    register_dataset(
        conn,
        dataset_id=DATASET_ID,
        name="Criteo Uplift Prediction Sample",
        source_type="criteo_public",
        provenance_mode="experimental",
        license_name="Criteo Research License",
        currency=None,
        min_date="2018-01-01",
        max_date="2018-01-01",
        supports_uplift=True,
        row_summary=summary,
        checksum=checksum,
        status="ready",
    )
    return summary
