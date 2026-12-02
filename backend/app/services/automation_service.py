from __future__ import annotations

import hashlib
import hmac
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import duckdb

from app.config import get_settings
from app.warehouse.db import _WRITE_LOCK, fetch_dicts, get_write_conn

_PII_KEYS = {"email", "phone", "customer_email", "address", "ip"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _scrub_pii(obj: Any) -> Any:
    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            if str(k).lower() in _PII_KEYS:
                cleaned[k] = "[REDACTED]"
            else:
                cleaned[k] = _scrub_pii(v)
        return cleaned
    if isinstance(obj, list):
        return [_scrub_pii(item) for item in obj[:10]]
    return obj


def compute_webhook_signature(raw_body: bytes, secret: str | None = None) -> str:
    """Compute hex-encoded HMAC-SHA256 digest for commerce webhook payloads."""
    key = (secret if secret is not None else get_settings().rona_webhook_secret).encode("utf-8")
    return hmac.new(key, raw_body, hashlib.sha256).hexdigest()


def ingest_commerce_webhook(
    raw_body: bytes,
    signature_header: str | None,
    source: str = "shopify",
) -> dict[str, Any]:
    """Verify HMAC-SHA256 signature, scrub PII, deduplicate by event_id, and persist webhook event."""
    if not signature_header:
        raise PermissionError("Invalid or missing X-RONA-Signature HMAC-SHA256 digest.")

    provided = signature_header.strip()
    if provided.lower().startswith("sha256="):
        provided = provided[7:].strip()

    expected = compute_webhook_signature(raw_body)
    if not hmac.compare_digest(provided.lower(), expected.lower()):
        raise PermissionError("Invalid or missing X-RONA-Signature HMAC-SHA256 digest.")

    payload = json.loads(raw_body.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Webhook payload must be a JSON object.")

    payload_hash = hashlib.sha256(raw_body).hexdigest()
    event_id = str(payload.get("event_id") or payload.get("id") or f"EVT-{payload_hash[:16].upper()}")
    event_type = str(payload.get("event_type") or payload.get("topic") or "order.updated")
    dataset_id = str(payload.get("dataset_id") or "external_webhook")

    scrubbed = _scrub_pii(payload)
    preview_str = json.dumps(scrubbed, ensure_ascii=False)[:300]
    now = _utc_now()

    with get_write_conn() as conn:
        existing = fetch_dicts(
            conn,
            "SELECT event_id FROM webhook_events WHERE event_id = ?",
            [event_id],
        )
        if existing:
            return {
                "event_id": event_id,
                "source": source,
                "event_type": event_type,
                "status": "duplicate_ignored",
                "duplicate": True,
                "signature_valid": True,
                "payload_hash": payload_hash,
            }

        conn.execute(
            """
            INSERT INTO webhook_events (
                event_id, source, event_type, dataset_id, signature_valid,
                payload_hash, payload_preview, received_at, status
            ) VALUES (?, ?, ?, ?, TRUE, ?, ?, ?, 'accepted')
            """,
            [event_id, source, event_type, dataset_id, payload_hash, preview_str, now],
        )

    return {
        "event_id": event_id,
        "source": source,
        "event_type": event_type,
        "status": "accepted",
        "duplicate": False,
        "signature_valid": True,
        "payload_hash": payload_hash,
    }


def list_webhook_events(limit: int = 25) -> list[dict[str, Any]]:
    with get_write_conn() as conn:
        rows = fetch_dicts(
            conn,
            "SELECT * FROM webhook_events ORDER BY received_at DESC LIMIT ?",
            [limit],
        )
    for r in rows:
        if r.get("received_at") is not None and hasattr(r["received_at"], "isoformat"):
            r["received_at"] = r["received_at"].isoformat()
    return rows


def list_and_seed_schedules() -> list[dict[str, Any]]:
    now = _utc_now()
    defaults = [
        (
            "sched_synthetic_refresh",
            "Synthetic Commerce Studio Refresh",
            "synthetic_commerce",
            12,
            True,
            now + timedelta(hours=12),
        ),
        (
            "sched_empirical_audit",
            "Empirical Warehouse Integrity Audit",
            "uci_retail_ii,olist_brazil",
            24,
            False,
            None,
        ),
    ]
    with get_write_conn() as conn:
        existing = fetch_dicts(conn, "SELECT schedule_id FROM scheduler_configs")
        if not existing:
            for sid, name, scope, hrs, enabled, next_run in defaults:
                conn.execute(
                    """
                    INSERT INTO scheduler_configs (
                        schedule_id, name, dataset_scope, interval_hours, enabled,
                        last_run_at, next_run_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, NULL, ?, ?)
                    """,
                    [sid, name, scope, hrs, enabled, next_run, now],
                )
        rows = fetch_dicts(conn, "SELECT * FROM scheduler_configs ORDER BY schedule_id ASC")
    for r in rows:
        for k in ("last_run_at", "next_run_at", "updated_at"):
            if r.get(k) is not None and hasattr(r[k], "isoformat"):
                r[k] = r[k].isoformat()
    return rows


def upsert_schedule(
    schedule_id: str,
    name: str,
    dataset_scope: str,
    interval_hours: int,
    enabled: bool,
) -> dict[str, Any]:
    if not (1 <= interval_hours <= 168):
        raise ValueError("interval_hours must be between 1 and 168.")

    now = _utc_now()
    next_run = now + timedelta(hours=interval_hours) if enabled else None

    with get_write_conn() as conn:
        existing = fetch_dicts(
            conn,
            "SELECT last_run_at FROM scheduler_configs WHERE schedule_id = ?",
            [schedule_id],
        )
        if existing:
            conn.execute(
                """
                UPDATE scheduler_configs
                SET name = ?, dataset_scope = ?, interval_hours = ?, enabled = ?,
                    next_run_at = ?, updated_at = ?
                WHERE schedule_id = ?
                """,
                [name, dataset_scope, interval_hours, enabled, next_run, now, schedule_id],
            )
        else:
            conn.execute(
                """
                INSERT INTO scheduler_configs (
                    schedule_id, name, dataset_scope, interval_hours, enabled,
                    last_run_at, next_run_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                [schedule_id, name, dataset_scope, interval_hours, enabled, next_run, now],
            )
        rows = fetch_dicts(
            conn,
            "SELECT * FROM scheduler_configs WHERE schedule_id = ?",
            [schedule_id],
        )

    out = rows[0]
    for k in ("last_run_at", "next_run_at", "updated_at"):
        if out.get(k) is not None and hasattr(out[k], "isoformat"):
            out[k] = out[k].isoformat()
    return out


def list_warehouse_backups() -> list[dict[str, Any]]:
    bdir = get_settings().backups_dir
    bdir.mkdir(parents=True, exist_ok=True)
    files = sorted(
        bdir.glob("*.duckdb.bak"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    out = []
    for p in files:
        st = p.stat()
        out.append({
            "filename": p.name,
            "size_mb": round(st.st_size / (1024 * 1024), 2),
            "created_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
        })
    return out


def create_manual_backup(label: str = "manual") -> dict[str, Any]:
    settings = get_settings()
    db_path = settings.rona_duckdb_path
    safe_label = re.sub(r"[^a-zA-Z0-9_-]", "", label)[:24] or "manual"
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    dest = settings.backups_dir / f"rona_backup_{safe_label}_{ts}.duckdb.bak"

    with _WRITE_LOCK:
        if not db_path.exists():
            raise FileNotFoundError("Active DuckDB warehouse file not found.")
        shutil.copy2(db_path, dest)

    st = dest.stat()
    return {
        "filename": dest.name,
        "size_mb": round(st.st_size / (1024 * 1024), 2),
        "created_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
    }


def restore_warehouse_backup(filename: str) -> dict[str, Any]:
    if not filename or Path(filename).name != filename or not filename.endswith(".duckdb.bak"):
        raise ValueError("Invalid backup filename.")

    settings = get_settings()
    bak_path = settings.backups_dir / filename
    if not bak_path.exists() or bak_path.stat().st_size == 0:
        raise FileNotFoundError(f"Backup snapshot not found or empty: {filename}")

    # Verify readability before replacing active warehouse
    verify_conn = duckdb.connect(str(bak_path), read_only=True)
    try:
        cur = verify_conn.cursor()
        try:
            cnt = int(cur.execute("SELECT COUNT(*) FROM dim_dataset").fetchone()[0])
        finally:
            cur.close()
    except Exception as exc:
        raise ValueError(f"Snapshot integrity check failed: {exc}") from exc
    finally:
        verify_conn.close()

    safety_name = None
    with _WRITE_LOCK:
        if settings.rona_duckdb_path.exists() and settings.rona_duckdb_path.stat().st_size > 0:
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            safety_name = f"rona_backup_pre_restore_{ts}.duckdb.bak"
            shutil.copy2(settings.rona_duckdb_path, settings.backups_dir / safety_name)
        shutil.copy2(bak_path, settings.rona_duckdb_path)

    # Ensure latest governance schema tables exist on restored file
    with get_write_conn():
        pass

    return {
        "restored": filename,
        "safety_snapshot": safety_name,
        "datasets_verified": cnt,
    }
