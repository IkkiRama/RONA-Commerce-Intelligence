from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.services.automation_service import compute_webhook_signature
from app.warehouse.connectors.synthetic_studio import ingest_synthetic_commerce
from app.warehouse.db import get_write_conn


def _setup_isolated_env(tmp_path: Path, monkeypatch) -> Path:
    data_dir = tmp_path / "data"
    db_file = data_dir / "warehouse" / "rona_auto_test.duckdb"
    monkeypatch.setenv("RONA_DATA_DIR", str(data_dir))
    monkeypatch.setenv("RONA_DUCKDB_PATH", str(db_file))
    monkeypatch.setenv("RONA_ADMIN_TOKEN", "test-admin-secret")
    monkeypatch.setenv("RONA_WEBHOOK_SECRET", "test-webhook-secret")
    get_settings.cache_clear()
    with get_write_conn(db_file) as conn:
        ingest_synthetic_commerce(conn, seed=42, n_customers=180, n_days=180)
    return db_file


def test_webhook_hmac_verification_pii_scrub_and_deduplication(tmp_path: Path, monkeypatch) -> None:
    _setup_isolated_env(tmp_path, monkeypatch)
    client = TestClient(app)

    payload = {
        "event_id": "EVT-SHOPIFY-9001",
        "event_type": "order.paid",
        "dataset_id": "external_webhook",
        "email": "buyer@example.com",
        "amount": 149.50,
    }
    raw_body = json.dumps(payload).encode("utf-8")

    # Reject missing or invalid HMAC signature
    assert client.post("/api/v1/webhooks/commerce", content=raw_body).status_code == 401
    assert (
        client.post(
            "/api/v1/webhooks/commerce",
            content=raw_body,
            headers={"X-RONA-Signature": "deadbeef"},
        ).status_code
        == 401
    )

    sig = compute_webhook_signature(raw_body, secret="test-webhook-secret")
    ok = client.post(
        "/api/v1/webhooks/commerce?source=shopify",
        content=raw_body,
        headers={"X-RONA-Signature": f"sha256={sig}"},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "accepted"
    assert ok.json()["duplicate"] is False

    # Replay same event_id -> idempotent duplicate_ignored
    dup = client.post(
        "/api/v1/webhooks/commerce?source=shopify",
        content=raw_body,
        headers={"X-RONA-Signature": sig},
    )
    assert dup.status_code == 200
    assert dup.json()["status"] == "duplicate_ignored"
    assert dup.json()["duplicate"] is True

    # Listed once & PII scrubbed
    events_resp = client.get("/api/v1/webhooks/events")
    assert events_resp.status_code == 200
    events = events_resp.json()["events"]
    assert len(events) == 1
    assert events[0]["event_id"] == "EVT-SHOPIFY-9001"
    assert "buyer@example.com" not in events[0]["payload_preview"]
    assert "[REDACTED]" in events[0]["payload_preview"]


def test_admin_backups_create_traversal_guard_and_restore(tmp_path: Path, monkeypatch) -> None:
    _setup_isolated_env(tmp_path, monkeypatch)
    client = TestClient(app)

    # Requires admin token
    assert client.post("/api/v1/admin/backups/create", json={"label": "ci"}).status_code == 403

    created = client.post(
        "/api/v1/admin/backups/create",
        json={"label": "ci"},
        headers={"X-RONA-Admin-Token": "test-admin-secret"},
    )
    assert created.status_code == 200
    fname = created.json()["filename"]
    assert fname.endswith(".duckdb.bak")

    listed = client.get("/api/v1/admin/backups")
    assert listed.status_code == 200
    assert any(b["filename"] == fname for b in listed.json()["backups"])

    # Block path traversal
    bad = client.post(
        "/api/v1/admin/backups/restore",
        json={"filename": "../evil.duckdb.bak"},
        headers={"X-RONA-Admin-Token": "test-admin-secret"},
    )
    assert bad.status_code == 400

    restored = client.post(
        "/api/v1/admin/backups/restore",
        json={"filename": fname},
        headers={"X-RONA-Admin-Token": "test-admin-secret"},
    )
    assert restored.status_code == 200
    assert restored.json()["restored"] == fname
    assert restored.json()["datasets_verified"] >= 1


def test_schedules_and_model_lab_candidate_training(tmp_path: Path, monkeypatch) -> None:
    _setup_isolated_env(tmp_path, monkeypatch)
    client = TestClient(app)

    scheds = client.get("/api/v1/admin/schedules")
    assert scheds.status_code == 200
    assert len(scheds.json()["schedules"]) >= 2

    upd = client.post(
        "/api/v1/admin/schedules",
        json={
            "schedule_id": "sched_synthetic_refresh",
            "name": "Synthetic Commerce Studio Refresh",
            "dataset_scope": "synthetic_commerce",
            "interval_hours": 6,
            "enabled": True,
        },
        headers={"X-RONA-Admin-Token": "test-admin-secret"},
    )
    assert upd.status_code == 200
    assert upd.json()["interval_hours"] == 6

    # Interactive candidate training works without admin token (promote=False)
    cand = client.post(
        "/api/v1/mlops/train",
        json={
            "dataset_id": "synthetic_commerce",
            "task_type": "churn_inactivity",
            "algorithm": "logistic",
            "horizon_days": 60,
            "promote": False,
        },
    )
    assert cand.status_code == 200
    model_id = cand.json()["registered"]["model_id"]
    assert cand.json()["registered"]["is_champion"] is False

    # Direct promote via train requires admin token
    deny = client.post(
        "/api/v1/mlops/train",
        json={
            "dataset_id": "synthetic_commerce",
            "task_type": "churn_inactivity",
            "algorithm": "logistic",
            "horizon_days": 60,
            "promote": True,
        },
    )
    assert deny.status_code == 403

    prom = client.post(
        "/api/v1/mlops/train",
        json={
            "dataset_id": "synthetic_commerce",
            "task_type": "churn_inactivity",
            "algorithm": "logistic",
            "horizon_days": 60,
            "promote": True,
        },
        headers={"X-RONA-Admin-Token": "test-admin-secret"},
    )
    assert prom.status_code == 200
    assert prom.json()["registered"]["is_champion"] is True
    assert prom.json()["current_champion"]["model_id"] != model_id


def test_security_headers_present_on_api_responses(tmp_path: Path, monkeypatch) -> None:
    _setup_isolated_env(tmp_path, monkeypatch)
    client = TestClient(app)

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    backups = client.get("/api/v1/admin/backups")
    assert backups.status_code == 200
    assert backups.headers.get("Cache-Control") == "no-store"
