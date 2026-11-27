# AGENTS.md — RONA Repository Rules & Engineering Guide

## Project Location & Windows Toolchain
- **Project Root**: `D:\laragon\www\rona`
- **Python 3.13.12 Virtualenv**: `D:\laragon\www\rona\backend\.venv\Scripts\python.exe` (created with `--system-site-packages` from `D:\miniconda3\python.exe`)
  - Invoke directly via `D:\laragon\www\rona\backend\.venv\Scripts\python.exe` (do not use `.ps1` activation scripts).
- **Node.js 24.12.0 (`npm 11.6.2`)**: `D:\laragon\bin\nodejs\node-v24.12.0-win-x64\node-v24.12.0-win-x64`
  - Prepend to `$env:Path` before frontend commands and always invoke `npm.cmd` / `npx.cmd`.
  - Do NOT use `node-v22.14.0-win-x64` (incomplete npm on this host); Node 24 is required for Next.js 15 + Tailwind v4 ESM compatibility.

## Core Engineering & Scientific Integrity Rules
1. **Never fabricate data or results**: Never invent observations, model metrics, experiment outcomes, testimonials, or business findings. Every reported metric must come directly from DuckDB queries or executed Python models.
2. **Strict Provenance Separation**: Every API response must carry a `ProvenanceEnvelope` (`empirical`, `synthetic`, `simulated`, `experimental`, `stale`, `unavailable`) and UI views must visibly display the active provenance badge and historical date window. Never mix unrelated datasets as one business.
3. **Correct Analytical Grain & Financial Definitions**:
   - Never treat GMV / `net_merchandise_value` as platform revenue or profit.
   - Only display `platform_revenue_amount`, `cogs_amount`, and `contribution_margin_amount` when present in the active dataset; otherwise mark `Unavailable in Source`.
   - Keep separate fact-table grains (`fact_orders`, `fact_order_items`, `fact_payments`, `fact_shipments`, `fact_reviews`) and aggregate before joining to prevent fan-out double counting.
4. **No Temporal or Customer Leakage**:
   - Churn/inactivity and CLV features must be computed strictly on `[T_min, T_cutoff]` and targets evaluated on `(T_cutoff, T_cutoff + H]`.
   - Delivery risk models must use only features available at checkout/order placement.
   - Recommendation splits must be user-temporal holdouts without future interactions.
   - Cohort heatmaps must distinguish unelapsed future periods (`null` / `Immature`) from `0%`.
5. **Security & Privacy**:
   - Pseudonymize customer and seller identifiers (`pseudo_id`); never expose PII in public endpoints, logs, or exports.
   - Read-only SQL workspace must open DuckDB with `read_only=True`, allow single-statement `SELECT`/`WITH` only, and reject DDL/DML/PRAGMA/COPY/ATTACH and file-reading table functions (`read_csv`, `read_parquet`, `read_json`, `read_text`, `glob`).
   - Never commit `.env` or secrets to git.
6. **Brand & Anti-AI-Slop**:
   - Design language: *Playful Editorial Commerce* (`Fraunces` editorial headings, `Manrope` UI, `DM Mono` tabular numbers).
   - Palette: Warm Cream `#FFF9F1`, Dark Cocoa `#382A32`, Tangerine `#F47748`, Raspberry `#E85C91`, plus accessible module pastels.
   - Do not reuse generic left-headline/right-chart SaaS gradient heroes, glassmorphism, or emoji navigation.
   - Bilingual UI (`en` and `id`) with natural, specific prose.

## Session Start & Verification
- At session start, read `AGENTS.md`, `docs/PROGRESS.md`, and task-relevant files only.
- Backend tests: `D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m pytest D:\laragon\www\rona\backend\tests -q`
- Frontend checks: `npx.cmd tsc --noEmit && npm.cmd run test -- --run && npm.cmd run build`
