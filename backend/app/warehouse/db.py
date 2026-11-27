from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import duckdb

from app.config import get_settings

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
_WRITE_LOCK = threading.RLock()


def ensure_schema(conn: duckdb.DuckDBPyConnection) -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    cur = conn.cursor()
    try:
        cur.execute(sql)
    finally:
        cur.close()


@contextmanager
def get_write_conn(db_path: Path | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    path = db_path or get_settings().rona_duckdb_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with _WRITE_LOCK:
        conn = duckdb.connect(str(path))
        try:
            ensure_schema(conn)
            yield conn
        finally:
            conn.close()


@contextmanager
def get_read_conn(db_path: Path | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    path = db_path or get_settings().rona_duckdb_path
    if not path.exists():
        with get_write_conn(path):
            pass
    conn = duckdb.connect(str(path), read_only=True)
    try:
        yield conn
    finally:
        conn.close()


def fetch_dicts(
    conn: duckdb.DuckDBPyConnection, query: str, params: list[Any] | tuple[Any, ...] = ()
) -> list[dict[str, Any]]:
    cur = conn.cursor()
    try:
        cur.execute(query, params)
        cols = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchall()
        return [dict(zip(cols, row)) for row in rows]
    finally:
        cur.close()


def get_dataset_meta(dataset_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_read_conn(db_path) as conn:
        rows = fetch_dicts(
            conn,
            "SELECT * FROM dim_dataset WHERE dataset_id = ?",
            [dataset_id],
        )
    if not rows:
        return None
    row = rows[0]
    row["row_summary"] = json.loads(row.get("row_summary_json") or "{}")
    return row
