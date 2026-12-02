# Contributing to RONA

Thank you for helping improve **RONA — Customer & Commerce Intelligence Platform**.

## 1. Local Development Setup

### Backend (`Python 3.13` + `FastAPI` + `DuckDB`)
```powershell
cd D:\laragon\www\rona
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
$env:PYTHONPATH = 'D:\laragon\www\rona\backend'
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### Frontend (`Node.js 24` + `Next.js 15` + `TypeScript`)
```powershell
$env:Path = 'D:\laragon\bin\nodejs\node-v24.12.0-win-x64\node-v24.12.0-win-x64;' + $env:Path
cd D:\laragon\www\rona\frontend
npm.cmd ci
npm.cmd run dev
```

## 2. Scientific & Engineering Standards

- **Zero Fabricated Results**: Never hardcode placeholder metrics, model scores, business findings, client logos, or synthetic testimonials. Every figure shown in docs or UI must come from an executed pipeline.
- **Strict Provenance & Dataset Isolation**: Every analytical endpoint returns `ProvenanceEnvelope` labeling `empirical`, `synthetic`, `simulated`, `experimental`, or `unavailable`. Never join across distinct `dataset_id` slices or equate GMV with platform revenue.
- **Zero Data Leakage**: Maintain strict point-in-time feature cutoffs `[T_min, T_cutoff]` vs `(T_cutoff, T_cutoff + H]` for predictive churn/CLV, latest-order temporal holdouts for recommendations, and checkout-time-only features for late-delivery risk.
- **Language Conventions**: Write source code, tests, docstrings, documentation, and Git commit messages in clear English. Keep user-facing UI translations updated in both `en` and `id` dictionaries inside `frontend/src/lib/i18n.ts`.

## 3. Verification Checklist (Required Before Commit / PR)

```powershell
# 1. Backend unit & API integration tests
$env:PYTHONPATH = 'D:\laragon\www\rona\backend'
D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# 2. Frontend typecheck, Vitest & production build (Node 24)
cd D:\laragon\www\rona\frontend
.\node_modules\.bin\tsc.cmd --noEmit
.\node_modules\.bin\vitest.cmd run
npm.cmd run build

# 3. Live headless Chromium Playwright E2E (with :8000 and :3000 running)
$env:RONA_RUN_E2E = '1'
D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_e2e_playwright.py -v
```
