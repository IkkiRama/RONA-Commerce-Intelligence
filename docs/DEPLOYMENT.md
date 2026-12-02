# RONA Deployment & Operations Guide (`docs/DEPLOYMENT.md`)

## Local Windows / Laragon Setup
1. **One-Command Launcher**:
   Run `D:\laragon\www\rona\scripts\start_rona.ps1` to clear stale listeners on ports `8000`/`3000` and start both production servers (`http://localhost:3000` and `http://127.0.0.1:8000`).
2. **Backend (Manual)**:
   ```powershell
   $env:PYTHONPATH='D:\laragon\www\rona\backend'
   D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir D:\laragon\www\rona\backend --host 127.0.0.1 --port 8000
   ```
3. **Frontend (Manual, Node.js 24)**:
   ```powershell
   $env:Path = 'D:\laragon\bin\nodejs\node-v24.12.0-win-x64\node-v24.12.0-win-x64;' + $env:Path
   Set-Location D:\laragon\www\rona\frontend
   npm.cmd run build
   npm.cmd run start
   ```
4. **Initial Data Ingestion**:
   Run `D:\laragon\www\rona\backend\.venv\Scripts\python.exe -m app.warehouse.bootstrap` inside `D:\laragon\www\rona\backend` to download/verify UCI Online Retail II, Olist Brazil, and the 50k Criteo Uplift Parquet shard, generate `synthetic_commerce` (`seed=42`), and populate `data/warehouse/rona.duckdb`.

## Docker Deployment
Run `docker compose up --build` from `D:\laragon\www\rona` to start `backend` (FastAPI + DuckDB persistent volume with `/api/v1/health` healthcheck) and `frontend` (Node 24 Alpine Next.js production server). Configure `RONA_ADMIN_TOKEN` and `RONA_WEBHOOK_SECRET` in `.env` before exposing ports externally.

## Free-Tier Cloud Deployment (Render + Vercel)
- **Backend (`render.yaml`)**: Deploy the `rona-api` blueprint from the repository root (`rootDir: backend`, free plan, auto-generated `RONA_PSEUDONYM_SALT`, `RONA_ADMIN_TOKEN`, `RONA_WEBHOOK_SECRET`). Update `RONA_CORS_ORIGINS` to match your Vercel origin.
- **Frontend (`frontend/vercel.json`)**: Import `frontend/` into Vercel (Framework: Next.js, Node.js 24.x), set `NEXT_PUBLIC_API_BASE_URL` to your `rona-api` URL (`https://rona-api.onrender.com`), and deploy with built-in HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`).
