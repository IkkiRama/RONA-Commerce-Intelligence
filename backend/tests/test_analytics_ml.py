from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.services.feature_store import build_point_in_time_customer_features
from app.services.growth_service import analyze_ab_experiment, compute_sample_size, optimize_promotion_budget, run_uplift_modeling, simulate_business_strategies
from app.services.predictive_service import _bgnbd_expected_purchases, run_churn_inactivity_pipeline, run_clv_modeling
from app.warehouse.connectors.synthetic_studio import ingest_synthetic_commerce
from app.warehouse.db import get_write_conn


def _seed_tmp_db(tmp_path: Path, monkeypatch) -> Path:
    db_file = tmp_path / "rona_ml_test.duckdb"
    monkeypatch.setenv("RONA_DUCKDB_PATH", str(db_file))
    get_settings.cache_clear()
    with get_write_conn(db_file) as conn:
        ingest_synthetic_commerce(conn, seed=42, n_customers=220, n_days=240)
    return db_file


def test_churn_temporal_no_future_leakage(tmp_path: Path, monkeypatch) -> None:
    _seed_tmp_db(tmp_path, monkeypatch)
    pit = build_point_in_time_customer_features("synthetic_commerce", horizon_days=60)
    assert pit["supported"] is True
    df = pit["frame"]
    # Features must reflect strictly <= cutoff_date
    cutoff = df["last_dt"].max()
    assert str(cutoff.date()) <= pit["cutoff_date"]
    assert "future_orders" not in pit["feature_columns"]
    assert "is_inactive_next_h" not in pit["feature_columns"]

    env = run_churn_inactivity_pipeline("synthetic_commerce", horizon_days=60, algorithm="logistic")
    assert env.data["supported"] is True
    assert 0.4 <= env.data["metrics"]["roc_auc"] <= 1.0
    assert 0.0 <= env.data["metrics"]["brier_score"] <= 0.5


def test_bgnbd_exact_hyp2f1_positive_when_a_lt_1() -> None:
    import numpy as np
    x = np.array([0.0, 2.0, 8.0])
    tx = np.array([0.0, 120.0, 280.0])
    T = np.array([200.0, 240.0, 320.0])
    res_lt = _bgnbd_expected_purchases(180.0, 0.55, 12.0, 0.70, 2.4, x, tx, T)
    res_gt = _bgnbd_expected_purchases(180.0, 0.55, 12.0, 1.40, 2.4, x, tx, T)
    assert np.all(res_lt > 0.0)
    assert np.all(res_gt > 0.0)


def test_clv_bgnbd_and_margin_separation(tmp_path: Path, monkeypatch) -> None:
    _seed_tmp_db(tmp_path, monkeypatch)
    env = run_clv_modeling("synthetic_commerce", horizon_days=90)
    assert env.data["supported"] is True
    assert env.data["supports_margin_clv"] is True
    assert env.data["metrics"]["gbdt_mae"] >= 0


def test_ab_testing_srm_cuped_and_bayesian(tmp_path: Path, monkeypatch) -> None:
    _seed_tmp_db(tmp_path, monkeypatch)
    ss = compute_sample_size(0.08, 15.0)
    assert ss["n_per_variant"] > 100

    # Valid balanced experiment from warehouse
    res = analyze_ab_experiment("synthetic_commerce", use_warehouse_experiment=True)
    assert res.data["srm"]["srm_detected"] is False
    assert res.data["cuped"] is not None
    assert 0.0 <= res.data["bayesian"]["prob_treatment_beats_control"] <= 1.0

    # Deliberate SRM imbalance must trigger warning
    srm_bad = analyze_ab_experiment(
        "synthetic_commerce",
        control_n=5000,
        control_conv=400,
        treatment_n=4200,
        treatment_conv=380,
        expected_split=0.5,
        use_warehouse_experiment=False,
    )
    assert srm_bad.data["srm"]["srm_detected"] is True


def test_uplift_promo_and_strategy_simulation(tmp_path: Path, monkeypatch) -> None:
    _seed_tmp_db(tmp_path, monkeypatch)
    up = run_uplift_modeling("synthetic_commerce")
    assert up.data["supported"] is True
    assert len(up.data["learners"]) == 4

    opt = optimize_promotion_budget(total_budget=10000.0)
    assert abs(sum(a["budget_share_pct"] for a in opt["allocations"]) - 100.0) <= 0.5
    assert opt["provenance_mode"] == "simulated"

    sim = simulate_business_strategies()
    assert len(sim["strategies"]) == 4
    assert sim["provenance_mode"] == "simulated"


def test_fastapi_end_to_end_routes(tmp_path: Path, monkeypatch) -> None:
    _seed_tmp_db(tmp_path, monkeypatch)
    client = TestClient(app)

    assert client.get("/api/v1/health").status_code == 200
    ov = client.get("/api/v1/bi/overview?dataset_id=synthetic_commerce")
    assert ov.status_code == 200
    assert ov.json()["provenance_mode"] == "synthetic"

    seg = client.get("/api/v1/customers/segments?dataset_id=synthetic_commerce&algorithm=kmeans")
    assert seg.status_code == 200
    assert len(seg.json()["data"]["profiles"]) >= 2

    rec = client.get("/api/v1/recsys/lab?dataset_id=synthetic_commerce")
    assert rec.status_code == 200
    assert len(rec.json()["data"]["benchmarks"]) == 6

    fc = client.get("/api/v1/ops/forecasting?dataset_id=synthetic_commerce")
    assert fc.status_code == 200
    assert len(fc.json()["data"]["benchmarks"]) == 5

    nlp = client.get("/api/v1/ops/reviews?dataset_id=synthetic_commerce")
    assert nlp.status_code == 200
    assert nlp.json()["data"]["supported"] is True

    # SQL injection guard via API
    bad_sql = client.post("/api/v1/data/sql", json={"sql": "DROP TABLE fact_orders"})
    assert bad_sql.status_code == 400
    good_sql = client.post("/api/v1/data/sql", json={"sql": "SELECT COUNT(*) AS n FROM fact_orders WHERE dataset_id = 'synthetic_commerce'"})
    assert good_sql.status_code == 200
    assert good_sql.json()["rows"][0]["n"] > 50

    # Admin protection on sync
    unauth = client.post("/api/v1/sync/run", json={"dataset_scope": "synthetic_commerce"})
    assert unauth.status_code == 403
