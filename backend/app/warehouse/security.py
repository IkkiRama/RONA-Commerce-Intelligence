from __future__ import annotations

import hashlib
import hmac
import re
from pathlib import Path
from typing import Any

import duckdb

from app.config import get_settings

FORBIDDEN_SQL_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "CREATE",
    "ALTER",
    "TRUNCATE",
    "REPLACE",
    "MERGE",
    "COPY",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "SET",
    "CALL",
    "LOAD",
    "INSTALL",
    "EXPORT",
    "IMPORT",
    "VACUUM",
)

FORBIDDEN_FILE_FUNCTIONS = (
    "read_csv",
    "read_csv_auto",
    "read_parquet",
    "read_json",
    "read_json_auto",
    "read_ndjson",
    "read_text",
    "read_blob",
    "parquet_scan",
    "csv_scan",
    "glob",
    "sqlite_scan",
    "postgres_scan",
    "mysql_scan",
    "httpfs",
)


class SqlSecurityError(ValueError):
    """Raised when a user-submitted SQL query violates read-only sandbox rules."""


def pseudonymize_id(raw_id: str | int | float | None, prefix: str) -> str:
    if raw_id is None:
        return f"{prefix}-ANON"
    raw_str = str(raw_id).strip()
    if not raw_str or raw_str.lower() in {"nan", "none", "null"}:
        return f"{prefix}-ANON"
    salt = get_settings().rona_pseudonym_salt.encode("utf-8")
    digest = hmac.new(salt, raw_str.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
    return f"{prefix}-{digest}"


def validate_readonly_sql(sql: str) -> str:
    cleaned = sql.strip()
    if not cleaned:
        raise SqlSecurityError("SQL query cannot be empty.")

    # Strip trailing single semicolon, reject multiple statements
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    # Remove single-quoted string literals and comments before keyword scanning
    no_comments = re.sub(r"--[^\n]*", " ", cleaned)
    no_comments = re.sub(r"/\*.*?\*/", " ", no_comments, flags=re.S)
    no_strings = re.sub(r"'(?:''|[^'])*'", "''", no_comments)

    if ";" in no_strings:
        raise SqlSecurityError("Only a single SELECT or WITH statement is permitted.")

    tokens = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", no_strings)
    if not tokens:
        raise SqlSecurityError("Invalid SQL syntax.")

    first_kw = tokens[0].upper()
    if first_kw not in {"SELECT", "WITH"}:
        raise SqlSecurityError(
            f"Only read-only SELECT or WITH queries are allowed (got {first_kw})."
        )

    upper_tokens = {t.upper() for t in tokens}
    blocked_kw = upper_tokens.intersection(FORBIDDEN_SQL_KEYWORDS)
    if blocked_kw:
        raise SqlSecurityError(
            f"Forbidden SQL keyword(s): {', '.join(sorted(blocked_kw))}."
        )

    lower_sql = no_strings.lower()
    for fn in FORBIDDEN_FILE_FUNCTIONS:
        if re.search(rf"\b{re.escape(fn)}\s*\(", lower_sql):
            raise SqlSecurityError(
                f"External file/network table function '{fn}' is blocked in SQL Workspace."
            )

    return cleaned


def execute_readonly_sql(
    sql: str,
    limit: int = 200,
    db_path: Path | None = None,
) -> dict[str, Any]:
    safe_limit = max(1, min(int(limit), 1000))
    validated_sql = validate_readonly_sql(sql)
    wrapped = f"SELECT * FROM ({validated_sql}) AS _rona_q LIMIT {safe_limit}"
    target = db_path or get_settings().rona_duckdb_path
    conn = duckdb.connect(str(target), read_only=True)
    try:
        cur = conn.execute(wrapped)
        columns = [d[0] for d in cur.description] if cur.description else []
        raw_rows = cur.fetchall()
        rows = [
            {col: (val.isoformat() if hasattr(val, "isoformat") else val) for col, val in zip(columns, row)}
            for row in raw_rows
        ]
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "limit_applied": safe_limit,
        }
    finally:
        conn.close()
