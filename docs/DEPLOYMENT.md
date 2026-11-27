# RONA Deployment & Operations Guide (`docs/DEPLOYMENT.md`)

## Local Windows / Laragon Setup
1. **Backend**:
   ```powershell
   D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir D:\laragon\www\rona\backend --host 127.0.0.1 --port 8000
   ```
2. **Frontend**:
   ```powershell
   $env:Path = 'D:\laragon\bin\nodejs\node-v20.14.0-win-x64\node-v20.14.0-win-x64;' + $env:Path
   Set-Location D:\laragon\www\rona\frontend
   npm.cmd run dev
   ```
3. **Initial Data Ingestion**:
   Run `D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m app.warehouse.bootstrap` inside `D:\laragon\www\rona\backend` to download/verify UCI Online Retail II & Olist datasets, generate `synthetic_commerce` (`seed=42`), and populate `data/warehouse/rona.duckdb`.

## Docker Deployment
Run `docker compose up --build` from `D:\laragon\www\rona` to start `backend` (FastAPI + DuckDB persistent volume) and `frontend` (Next.js standalone production server).
