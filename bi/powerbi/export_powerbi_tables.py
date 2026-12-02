from __future__ import annotations

import argparse
from pathlib import Path
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "warehouse" / "rona.duckdb"
TABLES = [
    "fact_orders",
    "fact_order_items",
    "fact_shipments",
    "dim_customer",
    "dim_product",
]


def export_dataset_for_powerbi(
    dataset_id: str,
    db_path: Path,
    out_dir: Path,
) -> dict[str, int]:
    """Export star-schema CSV slices for a single isolated dataset into Power BI Desktop import folder."""
    if not db_path.exists():
        raise FileNotFoundError(f"DuckDB warehouse not found: {db_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path), read_only=True)
    counts: dict[str, int] = {}
    try:
        ds_row = conn.execute(
            "SELECT dataset_id, provenance_mode, status FROM dim_dataset WHERE dataset_id = ?",
            [dataset_id],
        ).fetchone()
        if not ds_row:
            raise ValueError(f"Dataset '{dataset_id}' not found in dim_dataset.")

        safe_ds = dataset_id.replace("'", "''")
        for tbl in TABLES:
            csv_path = out_dir / f"{tbl}.csv"
            posix_csv = csv_path.resolve().as_posix().replace("'", "''")
            conn.execute(
                f"COPY (SELECT * FROM {tbl} WHERE dataset_id = '{safe_ds}') "
                f"TO '{posix_csv}' (HEADER, DELIMITER ',')"
            )
            row_cnt = int(
                conn.execute(
                    f"SELECT COUNT(*) FROM {tbl} WHERE dataset_id = ?",
                    [dataset_id],
                ).fetchone()[0]
            )
            counts[tbl] = row_cnt
            print(f"[PowerBI Export] {tbl}: {row_cnt:,} rows -> {csv_path}")
    finally:
        conn.close()
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export a RONA DuckDB star-schema dataset slice to Power BI CSVs."
    )
    parser.add_argument(
        "--dataset",
        default="olist_brazil",
        help="Isolated dataset_id from dim_dataset (default: olist_brazil)",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB,
        help="Path to rona.duckdb",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Destination directory for exported CSVs (default: bi/powerbi/exports/<dataset>)",
    )
    args = parser.parse_args()
    out_dir = args.out_dir or (ROOT / "bi" / "powerbi" / "exports" / args.dataset)
    export_dataset_for_powerbi(args.dataset, args.db_path, out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
