# RONA Automation & Synchronization (`docs/AUTOMATION.md`)

## 11-Step One-Click Update All Data Workflow
Triggered via `POST /api/v1/sync/run` (protected by mutex job lock to prevent concurrent duplicate runs):
1. Check configured sources & dataset version/checksums.
2. Retrieve new or changed data (skipping unchanged historical public archives).
3. Validate schemas, primary keys, and relational integrity (Pandera + SQL checks).
4. Create timestamped DuckDB `.bak` snapshot and transform into star-schema storage.
5. Refresh affected pseudonymous customer (`dim_customer`) and product (`dim_product`) profiles.
6. Recalculate Business Intelligence KPIs, RFM, cohorts, and retention tables.
7. Refresh eligible CLV and inactivity predictions using strict temporal cutoffs.
8. Update recommendation candidates and association rules.
9. Evaluate retraining & drift thresholds (PSI / KS).
10. Publish updated analytics cache and automated statistical briefing.
11. Generate step-by-step synchronization summary; on any validation failure, automatically restore `.bak` fallback.

## API Management Center
- Manages optional external connectors (`uci_repo`, `olist_mirror`, `ga4_bigquery`, `shopify`, `woocommerce`, `external_postgres`) with masked server-side credentials, connection testing, quota/BigQuery scan-byte dry-run guards (`BIGQUERY_MAX_BYTES_BILLED`), retry backoff, and circuit-breaker health tracking.

## Verified Commerce Webhooks, Persistent Schedules & Backup/Restore
- **Commerce Webhooks**: `POST /api/v1/webhooks/commerce` requires valid HMAC-SHA256 `X-RONA-Signature` (using `RONA_WEBHOOK_SECRET`), redacts sensitive PII fields (`email`, `phone`, `address`, `ip`) before preview logging, and deduplicates repeated deliveries by `event_id` in DuckDB `webhook_events`.
- **Persistent Schedules**: `GET /api/v1/admin/schedules` and admin-protected `POST /api/v1/admin/schedules` persist configurable refresh cadences (`1–168` hours) in `scheduler_configs`.
- **Snapshot Backups & Rollback**: Admin-protected `POST /api/v1/admin/backups/create` and `POST /api/v1/admin/backups/restore` enforce filename sanitization, DuckDB integrity checks on `.duckdb.bak` snapshots, and automatic pre-restore safety snapshots.
