from __future__ import annotations

from pathlib import Path
import pytest

from app.warehouse.connectors.csv_upload import ingest_uploaded_file
from app.warehouse.connectors.synthetic_studio import ingest_synthetic_commerce
from app.warehouse.db import fetch_dicts, get_write_conn
from app.warehouse.security import SqlSecurityError, execute_readonly_sql, pseudonymize_id, validate_readonly_sql
from app.warehouse.sync_engine import run_sync_pipeline
from app.warehouse.validation import validate_dataset_integrity


def test_sql_readonly_security_blocks_mutations_and_file_readers() -> None:
    assert validate_readonly_sql("SELECT 1 AS ok;") == "SELECT 1 AS ok"
    assert validate_readonly_sql("WITH x AS (SELECT 1) SELECT * FROM x") == "WITH x AS (SELECT 1) SELECT * FROM x"

    blocked_queries = [
        "DROP TABLE fact_orders",
        "DELETE FROM fact_orders WHERE 1=1",
        "INSERT INTO dim_dataset VALUES ('x','x','x','x','x',NULL,NULL,NULL,0,0,0,0,0,0,'{}',NULL,NULL,'ready')",
        "SELECT 1; DROP TABLE fact_orders",
        "PRAGMA table_info('fact_orders')",
        "SELECT * FROM read_csv('secret.csv')",
        "SELECT * FROM read_parquet('secret.parquet')",
        "COPY fact_orders TO 'dump.csv'",
    ]
    for q in blocked_queries:
        with pytest.raises(SqlSecurityError):
            validate_readonly_sql(q)


def test_pseudonymize_is_deterministic_and_non_pii() -> None:
    p1 = pseudonymize_id("customer-12345@example.com", "CUST")
    p2 = pseudonymize_id("customer-12345@example.com", "CUST")
    assert p1 == p2
    assert p1.startswith("CUST-")
    assert "example.com" not in p1
    assert pseudonymize_id(None, "UCI") == "UCI-ANON"


def test_synthetic_warehouse_grain_and_reconciliation(tmp_path: Path) -> None:
    db_file = tmp_path / "test_rona.duckdb"
    with get_write_conn(db_file) as conn:
        summary = ingest_synthetic_commerce(conn, seed=42, n_customers=120, n_days=120)
        assert summary["orders"] > 100
        report = validate_dataset_integrity(conn, "synthetic_commerce")
        assert report["all_passed"] is True

        # Verify SQL workspace read-only execution works against populated DB
    res = execute_readonly_sql("SELECT COUNT(*) AS n FROM fact_orders WHERE dataset_id = 'synthetic_commerce'", db_path=db_file)
    assert res["rows"][0]["n"] == summary["orders"]


def test_dataset_isolation_and_csv_upload(tmp_path: Path) -> None:
    db_file = tmp_path / "test_isolation.duckdb"
    csv_file = tmp_path / "sample_orders.csv"
    csv_file.write_text(
        "order_id,ordered_at,product_key,quantity,unit_price,customer_id,category\n"
        "ORD-1,2026-01-05,SKU-A,2,50.0,CUST-1,Home\n"
        "ORD-1,2026-01-05,SKU-B,1,30.0,CUST-1,Kitchen\n"
        "ORD-2,2026-01-06,SKU-A,1,50.0,CUST-2,Home\n",
        encoding="utf-8",
    )
    with get_write_conn(db_file) as conn:
        ingest_synthetic_commerce(conn, seed=7, n_customers=40, n_days=60)
        upl = ingest_uploaded_file(conn, csv_file, "Test Merchant", currency="USD")
        assert upl["orders"] == 2
        assert upl["order_items"] == 3

        rows = fetch_dicts(conn, "SELECT dataset_id, COUNT(*) AS cnt FROM fact_orders GROUP BY dataset_id ORDER BY dataset_id")
        counts = {r["dataset_id"]: r["cnt"] for r in rows}
        assert counts["upload_test_merchant"] == 2
        assert counts["synthetic_commerce"] > 20
        assert validate_dataset_integrity(conn, "upload_test_merchant")["all_passed"] is True


def test_sync_engine_runs_all_11_steps(tmp_path: Path) -> None:
    db_file = tmp_path / "test_sync.duckdb"
    summary = run_sync_pipeline(dataset_scope="synthetic_commerce", db_path=db_file)
    assert summary["validations"]["synthetic_commerce"] is True
    with get_write_conn(db_file) as conn:
        steps = fetch_dicts(conn, "SELECT step_number, status FROM sync_job_steps WHERE job_id = ? ORDER BY step_number", [summary["job_id"]])
        assert len(steps) == 11
        assert all(s["status"] == "completed" for s in steps)
