from __future__ import annotations

import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import openpyxl
from pydantic import BaseModel, Field

from app.config import get_settings
from app.services.bi_service import get_bi_overview, get_product_intelligence, get_sales_intelligence
from app.services.customer_service import (
    get_cohorts_and_retention,
    get_customer_360_detail,
    get_customer_journey,
    list_customers_360,
    run_customer_segmentation,
)
from app.services.feature_store import get_feature_store_catalog
from app.services.growth_service import (
    analyze_ab_experiment,
    compute_sample_size,
    evaluate_audience_builder,
    get_campaign_analytics,
    optimize_promotion_budget,
    run_uplift_modeling,
    simulate_business_strategies,
)
from app.services.automation_service import (
    create_manual_backup,
    ingest_commerce_webhook,
    list_and_seed_schedules,
    list_warehouse_backups,
    list_webhook_events,
    restore_warehouse_backup,
    upsert_schedule,
)
from app.services.mlops_service import (
    compute_feature_drift,
    get_model_performance_and_ood,
    get_schema_and_profiler,
    get_system_status_and_alerts,
    list_and_seed_api_connectors,
    list_model_registry,
    promote_or_rollback_model,
    register_model_version,
    test_api_connector,
    train_and_register_candidate,
)
from app.services.nlp_service import run_review_nlp_intelligence
from app.services.ops_service import (
    detect_transaction_anomalies,
    get_delivery_intelligence,
    get_geographic_analytics,
    get_inventory_intelligence,
    get_payments_and_pricing_intelligence,
    get_pricing_intelligence,
    get_seller_intelligence,
    run_demand_forecasting,
)
from app.services.predictive_service import run_churn_inactivity_pipeline, run_clv_modeling
from app.services.recsys_service import get_next_purchase_predictions, get_product_affinity, run_market_basket, run_recommendation_lab
from app.warehouse.connectors.csv_upload import MAX_UPLOAD_BYTES, ingest_uploaded_file
from app.warehouse.connectors.synthetic_studio import ingest_synthetic_commerce
from app.warehouse.db import fetch_dicts, get_read_conn, get_write_conn
from app.warehouse.security import SqlSecurityError, execute_readonly_sql
from app.warehouse.sync_engine import get_sync_status, run_sync_pipeline
from app.warehouse.validation import list_data_quality_reports

settings = get_settings()

app = FastAPI(
    title="RONA — Customer & Commerce Intelligence API",
    version="1.0.0",
    description="Open-source customer analytics, BI, ML, recommendations, A/B experimentation, causal uplift, and retail operations engine.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next: Any) -> Any:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith(("/api/v1/admin/", "/api/v1/webhooks/")):
        response.headers["Cache-Control"] = "no-store"
    return response


def require_admin(x_rona_admin_token: str | None = Header(default=None)) -> None:
    expected = get_settings().rona_admin_token
    if expected and x_rona_admin_token != expected:
        raise HTTPException(status_code=403, detail="Admin token required for protected workspace operation.")


# --- Request Bodies ---
class SqlQueryReq(BaseModel):
    sql: str
    limit: int = Field(default=200, ge=1, le=1000)


class AudienceReq(BaseModel):
    dataset_id: str
    logic: str = "AND"
    rules: list[dict[str, Any]] = Field(default_factory=list)
    exclude_rules: list[dict[str, Any]] = Field(default_factory=list)
    save_name: str | None = None


class AbAnalyzeReq(BaseModel):
    dataset_id: str
    experiment_name: str = "Checkout Offer Test"
    control_n: int | None = None
    control_conv: int | None = None
    treatment_n: int | None = None
    treatment_conv: int | None = None
    expected_split: float = 0.5
    alpha: float = 0.05
    use_warehouse_experiment: bool = True


class SampleSizeReq(BaseModel):
    baseline_rate: float = 0.08
    mde_relative_pct: float = 15.0
    alpha: float = 0.05
    power: float = 0.80
    daily_traffic: int = 2000


class PromoOptReq(BaseModel):
    total_budget: float = 10000.0
    max_discount_pct: float = 25.0
    min_margin_pct: float = 18.0


class StrategySimReq(BaseModel):
    base_customers: int = 5000
    base_aov: float = 120.0
    gross_margin_pct: float = 35.0


class SyntheticGenReq(BaseModel):
    seed: int = 42
    n_customers: int = Field(default=1200, ge=100, le=5000)
    n_days: int = Field(default=365, ge=60, le=730)
    churn_hazard: float = Field(default=0.22, ge=0.05, le=0.6)
    uplift_effect: float = Field(default=0.08, ge=0.0, le=0.25)


class SyncReq(BaseModel):
    dataset_scope: str = "all"
    force_download: bool = False


class FavoriteReq(BaseModel):
    item_type: str
    title: str
    route: str
    payload: dict[str, Any] = Field(default_factory=dict)
    note: str = ""


class BackupCreateReq(BaseModel):
    label: str = "manual"


class BackupRestoreReq(BaseModel):
    filename: str


class ScheduleUpsertReq(BaseModel):
    schedule_id: str = "sched_synthetic_refresh"
    name: str = "Synthetic Commerce Refresh"
    dataset_scope: str = "synthetic_commerce"
    interval_hours: int = Field(default=12, ge=1, le=168)
    enabled: bool = True


class ModelTrainReq(BaseModel):
    dataset_id: str = "uci_retail_ii"
    task_type: str = "churn_inactivity"
    algorithm: str = "lightgbm"
    horizon_days: int = Field(default=90, ge=30, le=365)
    promote: bool = False


# --- Health & Public Pulse ---
@app.get("/api/v1/health")
def health_check() -> dict[str, Any]:
    with get_read_conn() as conn:
        datasets = fetch_dicts(
            conn,
            "SELECT dataset_id, name, provenance_mode, license, currency, min_date, max_date, supports_events, supports_uplift, supports_reviews, supports_delivery, supports_inventory, supports_margins, row_summary_json, synced_at, status FROM dim_dataset ORDER BY provenance_mode ASC, dataset_id ASC",
        )
    for d in datasets:
        d["row_summary"] = json.loads(d.pop("row_summary_json", "{}") or "{}")
        for k in ("min_date", "max_date", "synced_at"):
            if d.get(k) is not None and hasattr(d[k], "isoformat"):
                d[k] = d[k].isoformat()
    return {"status": "ok", "service": "rona-api", "datasets": datasets}


@app.get("/api/v1/public/pulse")
def public_warehouse_pulse() -> dict[str, Any]:
    with get_read_conn() as conn:
        datasets = fetch_dicts(
            conn,
            "SELECT dataset_id, name, provenance_mode, license, currency, min_date, max_date, row_summary_json, status FROM dim_dataset WHERE status = 'ready' ORDER BY provenance_mode ASC, dataset_id ASC",
        )
        totals = fetch_dicts(
            conn,
            "SELECT COUNT(*) AS total_orders, COUNT(DISTINCT dataset_id) AS ready_datasets FROM fact_orders",
        )
    for d in datasets:
        d["row_summary"] = json.loads(d.pop("row_summary_json", "{}") or "{}")
        for k in ("min_date", "max_date"):
            if d.get(k) is not None and hasattr(d[k], "isoformat"):
                d[k] = d[k].isoformat()
    return {
        "ready_datasets": int(totals[0]["ready_datasets"]) if totals else 0,
        "total_orders_indexed": int(totals[0]["total_orders"]) if totals else 0,
        "datasets": datasets,
    }


# --- Business Intelligence ---
@app.get("/api/v1/bi/overview")
def api_bi_overview(
    dataset_id: str = Query("uci_retail_ii"),
    start_date: str | None = None,
    end_date: str | None = None,
) -> Any:
    return get_bi_overview(dataset_id, start_date=start_date, end_date=end_date)


@app.get("/api/v1/bi/sales")
def api_bi_sales(dataset_id: str = Query("uci_retail_ii")) -> Any:
    return get_sales_intelligence(dataset_id)


@app.get("/api/v1/bi/products")
def api_bi_products(dataset_id: str = Query("uci_retail_ii"), limit: int = 100) -> Any:
    return get_product_intelligence(dataset_id, limit=limit)


# --- Customer Intelligence ---
@app.get("/api/v1/customers/segments")
def api_segments(
    dataset_id: str = Query("uci_retail_ii"),
    algorithm: str = "kmeans",
    n_clusters: int = 4,
) -> Any:
    return run_customer_segmentation(dataset_id, algorithm=algorithm, n_clusters=n_clusters)


@app.get("/api/v1/customers/360")
def api_customers_360(dataset_id: str = Query("uci_retail_ii"), limit: int = 50, search: str | None = None) -> Any:
    return list_customers_360(dataset_id, limit=limit, search=search)


@app.get("/api/v1/customers/360/{customer_key}")
def api_customer_detail(customer_key: str, dataset_id: str = Query("uci_retail_ii")) -> Any:
    return get_customer_360_detail(dataset_id, customer_key)


@app.get("/api/v1/customers/cohorts")
def api_cohorts(dataset_id: str = Query("uci_retail_ii")) -> Any:
    return get_cohorts_and_retention(dataset_id)


@app.get("/api/v1/customers/journey")
def api_journey(dataset_id: str = Query("synthetic_commerce")) -> Any:
    return get_customer_journey(dataset_id)


# --- Predictive ML ---
@app.get("/api/v1/ml/churn")
def api_churn(
    dataset_id: str = Query("uci_retail_ii"),
    horizon_days: int = 90,
    algorithm: str = "lightgbm",
) -> Any:
    env = run_churn_inactivity_pipeline(dataset_id, horizon_days=horizon_days, algorithm=algorithm)
    if env.data.get("supported"):
        register_model_version(
            dataset_id=dataset_id,
            task_type="churn_inactivity",
            algorithm=algorithm,
            metrics=env.data["metrics"],
            params={"horizon_days": horizon_days},
            feature_names=[s["feature"] for s in env.data.get("shap_importance", [])],
            limitations="Non-contractual inactivity prediction; temporary inactivity != permanent churn.",
            cutoff_date=env.data.get("cutoff_date"),
            horizon_days=horizon_days,
            promote=False,
        )
    return env


@app.get("/api/v1/ml/clv")
def api_clv(dataset_id: str = Query("uci_retail_ii"), horizon_days: int = 180) -> Any:
    env = run_clv_modeling(dataset_id, horizon_days=horizon_days)
    if env.data.get("supported"):
        register_model_version(
            dataset_id=dataset_id,
            task_type="clv",
            algorithm="bgnbd_gamma_gamma_gbdt",
            metrics=env.data["metrics"],
            params={"horizon_days": horizon_days},
            feature_names=["recency", "frequency", "monetary", "tenure"],
            limitations="Gross CLV unless COGS/margins are supplied in source dataset.",
            cutoff_date=env.data.get("cutoff_date"),
            horizon_days=horizon_days,
            promote=False,
        )
    return env


# --- Recommendation Intelligence ---
@app.get("/api/v1/recsys/lab")
def api_recsys(dataset_id: str = Query("uci_retail_ii"), customer_key: str | None = None, top_k: int = 8) -> Any:
    return run_recommendation_lab(dataset_id, customer_key=customer_key, top_k=top_k)


@app.get("/api/v1/recsys/basket")
def api_basket(dataset_id: str = Query("uci_retail_ii"), min_support: float = 0.012, min_lift: float = 1.2) -> Any:
    return run_market_basket(dataset_id, min_support=min_support, min_lift=min_lift)


@app.get("/api/v1/recsys/next-purchase")
def api_next_purchase(dataset_id: str = Query("uci_retail_ii"), limit: int = 30) -> Any:
    return get_next_purchase_predictions(dataset_id, limit=limit)


@app.get("/api/v1/recsys/affinity")
def api_product_affinity(dataset_id: str = Query("uci_retail_ii"), product_key: str | None = None, limit: int = 12) -> Any:
    return get_product_affinity(dataset_id, product_key=product_key, limit=limit)


# --- Marketing, Experimentation & Causal Uplift ---
@app.get("/api/v1/growth/campaigns")
def api_campaigns(dataset_id: str = Query("synthetic_commerce")) -> Any:
    return get_campaign_analytics(dataset_id)


@app.post("/api/v1/growth/audiences")
def api_audiences(req: AudienceReq) -> Any:
    try:
        return evaluate_audience_builder(req.dataset_id, req.rules, logic=req.logic, exclude_rules=req.exclude_rules, save_name=req.save_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/growth/ab-testing/sample-size")
def api_sample_size(req: SampleSizeReq) -> dict[str, Any]:
    return compute_sample_size(req.baseline_rate, req.mde_relative_pct, alpha=req.alpha, power=req.power, daily_traffic=req.daily_traffic)


@app.post("/api/v1/growth/ab-testing/analyze")
def api_ab_analyze(req: AbAnalyzeReq) -> Any:
    return analyze_ab_experiment(
        req.dataset_id,
        experiment_name=req.experiment_name,
        control_n=req.control_n,
        control_conv=req.control_conv,
        treatment_n=req.treatment_n,
        treatment_conv=req.treatment_conv,
        expected_split=req.expected_split,
        alpha=req.alpha,
        use_warehouse_experiment=req.use_warehouse_experiment,
    )


@app.get("/api/v1/growth/uplift")
def api_uplift(dataset_id: str = Query("criteo_uplift"), outcome: str = Query("auto")) -> Any:
    return run_uplift_modeling(dataset_id, outcome=outcome)


@app.post("/api/v1/growth/promotions/optimize")
def api_promo_opt(req: PromoOptReq) -> dict[str, Any]:
    return optimize_promotion_budget(req.total_budget, req.max_discount_pct, req.min_margin_pct)


@app.post("/api/v1/growth/simulator")
def api_strategy_sim(req: StrategySimReq) -> dict[str, Any]:
    return simulate_business_strategies(req.base_customers, req.base_aov, req.gross_margin_pct)


# --- Retail Operations & NLP ---
@app.get("/api/v1/ops/forecasting")
def api_forecasting(dataset_id: str = Query("uci_retail_ii"), horizon_days: int = 28) -> Any:
    return run_demand_forecasting(dataset_id, horizon_days=horizon_days)


@app.get("/api/v1/ops/inventory")
def api_inventory(dataset_id: str = Query("synthetic_commerce")) -> Any:
    return get_inventory_intelligence(dataset_id)


@app.get("/api/v1/ops/delivery")
def api_delivery(dataset_id: str = Query("olist_brazil")) -> Any:
    return get_delivery_intelligence(dataset_id)


@app.get("/api/v1/ops/sellers")
def api_sellers(dataset_id: str = Query("olist_brazil")) -> Any:
    return get_seller_intelligence(dataset_id)


@app.get("/api/v1/ops/geography")
def api_geography(dataset_id: str = Query("olist_brazil")) -> Any:
    return get_geographic_analytics(dataset_id)


@app.get("/api/v1/ops/payments-pricing")
def api_payments_pricing(dataset_id: str = Query("olist_brazil")) -> Any:
    return get_payments_and_pricing_intelligence(dataset_id)


@app.get("/api/v1/ops/pricing")
def api_pricing(dataset_id: str = Query("uci_retail_ii")) -> Any:
    return get_pricing_intelligence(dataset_id)


@app.get("/api/v1/ops/anomalies")
def api_anomalies(dataset_id: str = Query("uci_retail_ii")) -> Any:
    return detect_transaction_anomalies(dataset_id)


@app.get("/api/v1/ops/reviews")
def api_reviews(dataset_id: str = Query("olist_brazil"), keyword: str | None = None) -> Any:
    return run_review_nlp_intelligence(dataset_id, keyword=keyword)


# --- Data Engineering, SQL Workspace, MLOps & Admin ---
@app.post("/api/v1/data/sql")
def api_readonly_sql(req: SqlQueryReq) -> dict[str, Any]:
    try:
        return execute_readonly_sql(req.sql, limit=req.limit)
    except SqlSecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL execution error: {exc}") from exc


@app.get("/api/v1/data/schema")
def api_schema(dataset_id: str = Query("uci_retail_ii")) -> dict[str, Any]:
    return get_schema_and_profiler(dataset_id)


@app.get("/api/v1/data/feature-store")
def api_feature_store(dataset_id: str = Query("uci_retail_ii")) -> dict[str, Any]:
    return get_feature_store_catalog(dataset_id)


@app.get("/api/v1/data/quality")
def api_data_quality() -> dict[str, Any]:
    with get_read_conn() as conn:
        return {"reports": list_data_quality_reports(conn)}


@app.post("/api/v1/data/upload")
async def api_upload_dataset(
    file: UploadFile = File(...),
    dataset_name: str = Form("Merchant Upload"),
    currency: str = Form("USD"),
) -> dict[str, Any]:
    raw_name = Path(file.filename or "upload.csv").name
    suffix = Path(raw_name).suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise HTTPException(status_code=400, detail="Only .csv and .xlsx files are supported.")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 25 MB limit.")

    tmp_file = get_settings().uploads_dir / f"{uuid.uuid4().hex}_{raw_name}"
    tmp_file.write_bytes(data)
    try:
        with get_write_conn() as conn:
            result = ingest_uploaded_file(conn, tmp_file, dataset_name=dataset_name, currency=currency)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        tmp_file.unlink(missing_ok=True)


@app.get("/api/v1/mlops/registry")
def api_model_registry(dataset_id: str | None = None) -> dict[str, Any]:
    return {"models": list_model_registry(dataset_id)}


@app.post("/api/v1/mlops/registry/{model_id}/promote", dependencies=[Depends(require_admin)])
def api_promote_model(model_id: str) -> dict[str, Any]:
    try:
        return promote_or_rollback_model(model_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/mlops/train")
def api_train_model(
    req: ModelTrainReq,
    x_rona_admin_token: str | None = Header(default=None),
) -> dict[str, Any]:
    if req.promote:
        require_admin(x_rona_admin_token)
    try:
        return train_and_register_candidate(
            dataset_id=req.dataset_id,
            task_type=req.task_type,
            algorithm=req.algorithm,
            horizon_days=req.horizon_days,
            promote=req.promote,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/mlops/drift")
def api_drift(dataset_id: str = Query("uci_retail_ii")) -> dict[str, Any]:
    return compute_feature_drift(dataset_id)


@app.get("/api/v1/mlops/performance")
def api_model_performance(dataset_id: str = Query("uci_retail_ii")) -> dict[str, Any]:
    return get_model_performance_and_ood(dataset_id)


@app.get("/api/v1/system/status")
def api_system_status(dataset_id: str | None = None) -> dict[str, Any]:
    return get_system_status_and_alerts(dataset_id)


@app.get("/api/v1/system/alerts")
def api_system_alerts(dataset_id: str = Query("uci_retail_ii")) -> dict[str, Any]:
    return {"dataset_id": dataset_id, "alerts": get_system_status_and_alerts(dataset_id)["alerts"]}


def _xlsx_safe(val: Any) -> Any:
    if isinstance(val, str) and val.startswith(("=", "+", "-", "@")):
        return f"'{val}"
    return val


@app.get("/api/v1/data/export/xlsx")
def api_export_xlsx(dataset_id: str = Query("uci_retail_ii")) -> StreamingResponse:
    env = get_bi_overview(dataset_id)
    wb = openpyxl.Workbook()
    ws_kpi = wb.active
    ws_kpi.title = "Overview_KPIs"
    ws_kpi.append(["Metric", "Value", "Dataset", "Provenance", "Currency"])
    for key, val in env.data["kpis"].items():
        if isinstance(val, dict):
            val = json.dumps(val)
        ws_kpi.append([_xlsx_safe(key), _xlsx_safe(val), _xlsx_safe(env.dataset_name), env.provenance_mode.upper(), env.currency or "N/A"])

    ws_trend = wb.create_sheet("Monthly_Trend")
    trend = env.data.get("monthly_trend") or []
    if trend:
        cols = list(trend[0].keys())
        ws_trend.append(cols)
        for row in trend:
            ws_trend.append([_xlsx_safe(row.get(c)) for c in cols])

    ws_cat = wb.create_sheet("Top_Categories")
    cats = env.data.get("top_categories") or []
    if cats:
        cols = list(cats[0].keys())
        ws_cat.append(cols)
        for row in cats:
            ws_cat.append([_xlsx_safe(row.get(c)) for c in cols])

    ws_notes = wb.create_sheet("Provenance_Notes")
    ws_notes.append(["Field", "Detail"])
    ws_notes.append(["Dataset ID", env.dataset_id])
    ws_notes.append(["Provenance Mode", env.provenance_mode])
    ws_notes.append(["Window", f"{env.date_range.min_date} to {env.date_range.max_date}"])
    ws_notes.append(["Analytical Grain", env.analytical_grain])
    ws_notes.append(["Methodology Note", _xlsx_safe(env.methodology_note)])
    for w in env.warnings:
        ws_notes.append(["Warning", _xlsx_safe(w)])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="rona_{dataset_id}_report.xlsx"'},
    )


@app.post("/api/v1/synthetic/generate")
def api_synthetic_generate(req: SyntheticGenReq) -> dict[str, Any]:
    with get_write_conn() as conn:
        return ingest_synthetic_commerce(
            conn,
            seed=req.seed,
            n_customers=req.n_customers,
            n_days=req.n_days,
            churn_hazard=req.churn_hazard,
            uplift_effect=req.uplift_effect,
        )


@app.get("/api/v1/sync/status")
def api_sync_status() -> dict[str, Any]:
    return get_sync_status()


@app.post("/api/v1/sync/run", dependencies=[Depends(require_admin)])
def api_sync_run(req: SyncReq) -> dict[str, Any]:
    try:
        return run_sync_pipeline(dataset_scope=req.dataset_scope, force_download=req.force_download)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/v1/connectors")
def api_connectors() -> dict[str, Any]:
    return {"connectors": list_and_seed_api_connectors()}


@app.post("/api/v1/connectors/{connector_id}/test", dependencies=[Depends(require_admin)])
def api_connector_test(connector_id: str) -> dict[str, Any]:
    try:
        return test_api_connector(connector_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/favorites")
def api_list_favorites() -> dict[str, Any]:
    with get_read_conn() as conn:
        rows = fetch_dicts(conn, "SELECT * FROM workspace_favorites ORDER BY created_at DESC")
    for r in rows:
        r["payload"] = json.loads(r.pop("payload_json", "{}") or "{}")
        if hasattr(r.get("created_at"), "isoformat"):
            r["created_at"] = r["created_at"].isoformat()
    return {"favorites": rows}


@app.post("/api/v1/favorites")
def api_add_favorite(req: FavoriteReq) -> dict[str, Any]:
    fid = f"FAV-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with get_write_conn() as conn:
        conn.execute(
            "INSERT INTO workspace_favorites VALUES (?, ?, ?, ?, ?, ?, ?)",
            [fid, req.item_type, req.title, req.route, json.dumps(req.payload), req.note, now],
        )
    return {"favorite_id": fid, "status": "saved"}


@app.delete("/api/v1/favorites/{favorite_id}")
def api_del_favorite(favorite_id: str) -> dict[str, Any]:
    with get_write_conn() as conn:
        conn.execute("DELETE FROM workspace_favorites WHERE favorite_id = ?", [favorite_id])
    return {"deleted": favorite_id}


# --- Verified Commerce Webhooks, Backups & Persistent Schedules ---
@app.post("/api/v1/webhooks/commerce")
async def api_commerce_webhook(
    request: Request,
    x_rona_signature: str | None = Header(default=None),
    source: str = Query("shopify"),
) -> dict[str, Any]:
    raw_body = await request.body()
    try:
        return ingest_commerce_webhook(raw_body, x_rona_signature, source=source)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/webhooks/events")
def api_list_webhook_events(limit: int = Query(25, ge=1, le=200)) -> dict[str, Any]:
    return {"events": list_webhook_events(limit=limit)}


@app.get("/api/v1/admin/backups")
def api_list_backups() -> dict[str, Any]:
    return {"backups": list_warehouse_backups()}


@app.post("/api/v1/admin/backups/create", dependencies=[Depends(require_admin)])
def api_create_backup(req: BackupCreateReq) -> dict[str, Any]:
    try:
        return create_manual_backup(label=req.label)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/admin/backups/restore", dependencies=[Depends(require_admin)])
def api_restore_backup(req: BackupRestoreReq) -> dict[str, Any]:
    try:
        return restore_warehouse_backup(req.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/admin/schedules")
def api_list_schedules() -> dict[str, Any]:
    return {"schedules": list_and_seed_schedules()}


@app.post("/api/v1/admin/schedules", dependencies=[Depends(require_admin)])
def api_upsert_schedule(req: ScheduleUpsertReq) -> dict[str, Any]:
    try:
        return upsert_schedule(
            schedule_id=req.schedule_id,
            name=req.name,
            dataset_scope=req.dataset_scope,
            interval_hours=req.interval_hours,
            enabled=req.enabled,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
