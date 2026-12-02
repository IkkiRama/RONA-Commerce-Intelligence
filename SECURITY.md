# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.0.x` | Yes |
| `< 1.0.0` | No |

## Enforced Security & Privacy Controls

RONA treats customer privacy, analytical integrity, and workspace sandboxing as core design requirements:

1. **Zero Raw PII Storage & Pseudonymization**
   - External buyer/seller identifiers are pseudonymized deterministically via HMAC-SHA256 using `RONA_PSEUDONYM_SALT` (`app/warehouse/security.py`).
   - Geographic analysis aggregates locations to state/country centroids (`dim_location`) rather than street addresses.
   - Commerce webhook payloads scrub sensitive keys (`email`, `phone`, `customer_email`, `address`, `ip`) to `[REDACTED]` before persisting audit previews.

2. **Read-Only DuckDB SQL Sandbox**
   - The SQL Workspace (`POST /api/v1/data/sql`) opens DuckDB with `read_only=True`.
   - Only single-statement `SELECT` or `WITH` queries are permitted; `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `COPY`, `ATTACH`, `PRAGMA`, and file-reading table functions (`read_csv`, `read_parquet`, `read_json`, `glob`) are blocked prior to execution.

3. **Signed Commerce Webhooks & Idempotency**
   - `POST /api/v1/webhooks/commerce` requires a valid HMAC-SHA256 digest in `X-RONA-Signature` computed against `RONA_WEBHOOK_SECRET`, verified via constant-time `hmac.compare_digest`, and deduplicated by `event_id`.

4. **Protected Admin Endpoints & Path Guards**
   - Warehouse synchronization (`POST /api/v1/sync/run`), backup creation/restore (`POST /api/v1/admin/backups/*`), schedule updates (`POST /api/v1/admin/schedules`), connector health probes (`POST /api/v1/connectors/*/test`), and model Champion promotion (`POST /api/v1/mlops/registry/*/promote`) require `X-RONA-Admin-Token`.
   - Backup restoration enforces strict single-segment `.duckdb.bak` filename validation and pre-restore DuckDB readability checks.

5. **Spreadsheet Formula Neutralization & HTTP Security Headers**
   - CSV and XLSX exports neutralize leading `=`, `+`, `-`, and `@` cells.
   - API responses and Vercel frontend routes enforce `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Cache-Control: no-store` on `/api/v1/admin/` and `/api/v1/webhooks/`.

## Reporting a Vulnerability

If you discover a security issue, please **do not** open a public GitHub issue with exploit details. Instead, open a private security advisory on the repository or contact the maintainer directly with reproduction steps, affected endpoint/file, and impact assessment. Keep local secrets inside `.env` (never committed).
