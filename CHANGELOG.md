# Changelog

## [1.0.0] — 2026-11-28
- Added verified commerce webhook receiver (`POST /api/v1/webhooks/commerce` with HMAC-SHA256 `X-RONA-Signature` verification, PII scrubbing, and `event_id` deduplication) plus `GET /api/v1/webhooks/events`.
- Added persistent DuckDB sync scheduler (`GET/POST /api/v1/admin/schedules`) and protected warehouse snapshot backup & verified rollback endpoints (`GET /api/v1/admin/backups`, `POST /api/v1/admin/backups/create`, `POST /api/v1/admin/backups/restore`), wired into System → Sync Center.
- Added interactive Model Lab candidate trainer (`POST /api/v1/mlops/train`) with Champion comparison and guarded promotion in `/workspace/data/models`.
- Generated 3 reproducible `nbformat v4.5` Jupyter notebooks in `notebooks/` with verified empirical DuckDB outputs.
- Added automated webhook/backup/trainer pytest coverage and headless Chromium Playwright E2E verification (`backend/tests/test_e2e_playwright.py`).

## [0.3.0] — 2026-11-27
- Added streaming 50,000-row random sample ingestion of `criteo_uplift` v2.1 (`EXPERIMENTAL`) from HuggingFace Parquet shard with `visit`/`conversion` target switcher on Uplift Modeling.
- Upgraded BG/NBD + Gamma-Gamma CLV to exact `scipy.special.hyp2f1` expectation and Gamma-Gamma MLE (`p, q, v`).
- Added dedicated routes for Product Affinity (`/workspace/recommendations/affinity`), Pricing Intelligence (`/workspace/ops/pricing`), Model Performance & OOD Monitor (`/workspace/data/performance`), and System Status & Changelog (`/workspace/system/changelog`) — reaching 38 workspace routes across all 7 navigation groups.
- Added multi-sheet `.xlsx` export (`/api/v1/data/export/xlsx`), vector `.svg` chart export, shareable `?dataset=` links, and topbar warehouse Alerts popover.

## [0.2.0] — 2026-11-27
- Completed full end-to-end RONA Customer & Commerce Intelligence Platform across Phases 0–10 at `D:\laragon\www\rona`.
- Ingested verified empirical datasets (`uci_retail_ii`, `olist_brazil`) alongside reproducible `synthetic_commerce` (`seed=42`).
- Executed empirical benchmarks generating 5 case studies in `docs/case_studies/`, updated `docs/MODEL_REGISTRY.md`, and added reproducible Power BI scripts (`bi/powerbi/`), Docker Compose, and GitHub Actions CI.

## [0.1.0] — 2026-11-27
- Initialized RONA Customer & Commerce Intelligence Platform modular monorepo in `D:\laragon\www\rona`.
