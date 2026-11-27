from __future__ import annotations

from typing import Any

import duckdb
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
CRITEO_PARQUET_SHARD_URL = (
    "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/refs%2Fconvert%2Fparquet/default/train/0003.parquet"
)


def ingest_criteo_uplift(
    conn: duckdb.DuckDBPyConnection,
    force_download: bool = False,
    max_rows: int = 50000,
) -> dict[str, Any]:
    """Ingest a 50,000-row random sample from Criteo Uplift v2.1 Parquet shard (both treatment & control)."""
    settings = get_settings()
    raw_dir = settings.raw_dir / "criteo"
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest_parquet = raw_dir / "criteo_sample_50k.parquet"

    if not dest_parquet.exists() or dest_parquet.stat().st_size == 0 or force_download:
        try:
            tmp_conn = duckdb.connect()
            try:
                tmp_conn.execute(
                    f"""
                    COPY (
                        SELECT f0, f1, f2, f3, treatment, exposure, visit, conversion
                        FROM read_parquet('{CRITEO_PARQUET_SHARD_URL}')
                        USING SAMPLE {int(max_rows)} ROWS (reservoir, 42)
                    ) TO '{dest_parquet.as_posix()}' (FORMAT PARQUET)
                    """
                )
            finally:
                tmp_conn.close()
        except Exception as exc:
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
                row_summary={"error": str(exc)},
                checksum=None,
                status="unavailable",
            )
            return {"status": "unavailable", "error": str(exc)}

    checksum = sha256_file(dest_parquet)
    populate_dim_date(conn)
    clear_dataset_rows(conn, DATASET_ID)

    df = pd.read_parquet(dest_parquet)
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
        "pre_covariate_x": df["f0"].astype(float),
        "f0": df["f0"].astype(float),
        "f1": df["f1"].astype(float),
        "f2": df["f2"].astype(float),
        "f3": df["f3"].astype(float),
        "visit": df["visit"].astype(int),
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
        "control_count": int((exp_df["treatment"] == 0).sum()),
        "treatment_count": int((exp_df["treatment"] == 1).sum()),
        "visit_rate": round(float(exp_df["visit"].mean()), 5),
        "conversion_rate": round(float(exp_df["conversion"].mean()), 5),
        "source_url": CRITEO_PARQUET_SHARD_URL,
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
