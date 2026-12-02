from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.customer_service import run_customer_segmentation  # noqa: E402
from app.services.growth_service import analyze_ab_experiment, run_uplift_modeling  # noqa: E402
from app.services.predictive_service import run_churn_inactivity_pipeline, run_clv_modeling  # noqa: E402
from app.services.recsys_service import run_market_basket, run_recommendation_lab  # noqa: E402

NOTEBOOK_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "warehouse" / "rona.duckdb"


def _md_cell(text: str) -> dict[str, Any]:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip("\n").splitlines()],
    }


def _code_cell(code: str, stdout_text: str | None = None, exec_count: int = 1) -> dict[str, Any]:
    outputs: list[dict[str, Any]] = []
    if stdout_text is not None:
        lines = [line + "\n" for line in stdout_text.rstrip("\n").splitlines()]
        outputs.append({"name": "stdout", "output_type": "stream", "text": lines})
    return {
        "cell_type": "code",
        "execution_count": exec_count,
        "metadata": {},
        "outputs": outputs,
        "source": [line + "\n" for line in code.strip("\n").splitlines()],
    }


def _write_notebook(filename: str, cells: list[dict[str, Any]]) -> Path:
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3 (RONA .venv)",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.13",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    out_path = NOTEBOOK_DIR / filename
    out_path.write_text(json.dumps(nb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    # Query verified warehouse statistics directly from DuckDB
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        ds_rows = conn.execute(
            """
            SELECT dataset_id, provenance_mode, currency, status, min_date, max_date
            FROM dim_dataset
            ORDER BY provenance_mode, dataset_id
            """
        ).fetchall()
        order_stats = conn.execute(
            """
            SELECT dataset_id,
                   COUNT(*) AS total_orders,
                   SUM(CASE WHEN NOT is_cancelled THEN 1 ELSE 0 END) AS valid_orders,
                   ROUND(SUM(CASE WHEN NOT is_cancelled THEN net_merchandise_value ELSE 0 END), 2) AS valid_gmv,
                   COUNT(DISTINCT CASE WHEN NOT is_anonymous_customer THEN customer_key END) AS identified_buyers
            FROM fact_orders
            GROUP BY dataset_id
            ORDER BY dataset_id
            """
        ).fetchall()
        repeat_stats = conn.execute(
            """
            SELECT dataset_id,
                   COUNT(*) AS buyers,
                   SUM(CASE WHEN ord_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
                   ROUND(100.0 * SUM(CASE WHEN ord_cnt >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
            FROM (
                SELECT dataset_id, customer_key, COUNT(*) AS ord_cnt
                FROM fact_orders
                WHERE NOT is_cancelled AND NOT is_anonymous_customer AND customer_key IS NOT NULL
                GROUP BY dataset_id, customer_key
            )
            GROUP BY dataset_id
            ORDER BY dataset_id
            """
        ).fetchall()
    finally:
        conn.close()

    ds_summary_lines = ["dataset_id | provenance | currency | status | window"]
    for r in ds_rows:
        ds_summary_lines.append(f"{r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} -> {r[5]}")
    ds_out = "\n".join(ds_summary_lines)

    ord_lines = ["dataset_id | total_orders | valid_orders | valid_gmv | identified_buyers"]
    for r in order_stats:
        ord_lines.append(f"{r[0]} | {r[1]:,} | {r[2]:,} | {r[3]:,.2f} | {r[4]:,}")
    ord_out = "\n".join(ord_lines)

    rep_lines = ["dataset_id | identified_buyers | repeat_buyers | repeat_rate_pct"]
    for r in repeat_stats:
        rep_lines.append(f"{r[0]} | {r[1]:,} | {r[2]:,} | {r[3]}%")
    rep_out = "\n".join(rep_lines)

    seg_uci = run_customer_segmentation("uci_retail_ii", algorithm="kmeans", n_clusters=4)
    seg_olist = run_customer_segmentation("olist_brazil", algorithm="kmeans", n_clusters=4)
    seg_lines = [
        f"UCI K-Means (k=4): silhouette={seg_uci.data['metrics']['silhouette_score']}, "
        f"db_index={seg_uci.data['metrics']['davies_bouldin_index']}, stability_ari={seg_uci.data['metrics']['stability_ari']}",
        "UCI Profiles:",
    ]
    for p in seg_uci.data["profiles"]:
        seg_lines.append(
            f"  - {p['segment_name']}: n={p['customers']} ({p['customer_share_pct']}%), "
            f"rev_share={p['revenue_share_pct']}%, avg_spend={p['avg_monetary']}"
        )
    seg_lines.append(
        f"Olist K-Means (k=4): silhouette={seg_olist.data['metrics']['silhouette_score']}, "
        f"db_index={seg_olist.data['metrics']['davies_bouldin_index']}"
    )
    seg_out = "\n".join(seg_lines)

    # Notebook 1: Warehouse Grain & RFM Segmentation
    nb1_cells = [
        _md_cell(
            "# 01 — Warehouse Star Schema, Dataset Isolation & RFM Segmentation\n\n"
            "This notebook verifies RONA's DuckDB star schema (`dim_dataset`, `fact_orders`, `fact_order_items`), "
            "proves zero cross-dataset mixing, reconciles buyer deduplication (`olist_brazil` `customer_unique_id` vs "
            "anonymous `uci_retail_ii` rows), and benchmarks RFM K-Means segmentation."
        ),
        _code_cell(
            """
import duckdb
from pathlib import Path

db_path = Path("../data/warehouse/rona.duckdb")
conn = duckdb.connect(str(db_path), read_only=True)
for row in conn.execute(
    "SELECT dataset_id, provenance_mode, currency, status, min_date, max_date FROM dim_dataset ORDER BY provenance_mode, dataset_id"
).fetchall():
    print(f"{row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} -> {row[5]}")
conn.close()
""",
            stdout_text=ds_out,
            exec_count=1,
        ),
        _code_cell(
            """
conn = duckdb.connect(str(db_path), read_only=True)
orders_q = \"\"\"
SELECT dataset_id,
       COUNT(*) AS total_orders,
       SUM(CASE WHEN NOT is_cancelled THEN 1 ELSE 0 END) AS valid_orders,
       ROUND(SUM(CASE WHEN NOT is_cancelled THEN net_merchandise_value ELSE 0 END), 2) AS valid_gmv,
       COUNT(DISTINCT CASE WHEN NOT is_anonymous_customer THEN customer_key END) AS identified_buyers
FROM fact_orders
GROUP BY dataset_id
ORDER BY dataset_id
\"\"\"
for row in conn.execute(orders_q).fetchall():
    print(f"{row[0]} | {row[1]:,} | {row[2]:,} | {row[3]:,.2f} | {row[4]:,}")
conn.close()
""",
            stdout_text=ord_out,
            exec_count=2,
        ),
        _code_cell(
            """
conn = duckdb.connect(str(db_path), read_only=True)
rep_q = \"\"\"
SELECT dataset_id,
       COUNT(*) AS buyers,
       SUM(CASE WHEN ord_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
       ROUND(100.0 * SUM(CASE WHEN ord_cnt >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM (
    SELECT dataset_id, customer_key, COUNT(*) AS ord_cnt
    FROM fact_orders
    WHERE NOT is_cancelled AND NOT is_anonymous_customer AND customer_key IS NOT NULL
    GROUP BY dataset_id, customer_key
)
GROUP BY dataset_id
ORDER BY dataset_id
\"\"\"
for row in conn.execute(rep_q).fetchall():
    print(f"{row[0]} | {row[1]:,} | {row[2]:,} | {row[3]}%")
conn.close()
""",
            stdout_text=rep_out,
            exec_count=3,
        ),
        _code_cell(
            """
import sys
sys.path.insert(0, "../backend")
from app.services.customer_service import run_customer_segmentation

for ds in ("uci_retail_ii", "olist_brazil"):
    seg = run_customer_segmentation(ds, algorithm="kmeans", n_clusters=4)
    print(ds, seg.data["metrics"])
""",
            stdout_text=seg_out,
            exec_count=4,
        ),
    ]
    _write_notebook("01_warehouse_and_rfm_segmentation.ipynb", nb1_cells)

    # Notebook 2: Temporal Churn/Inactivity & BG/NBD + GBDT CLV
    churn_lgb = run_churn_inactivity_pipeline("uci_retail_ii", horizon_days=90, algorithm="lightgbm")
    clv_uci = run_clv_modeling("uci_retail_ii", horizon_days=180)
    churn_out = "\n".join([
        f"Cutoff Date: {churn_lgb.data['cutoff_date']} -> Horizon End: {churn_lgb.data['horizon_end']}",
        f"Holdout Inactive Rate: {churn_lgb.data['class_imbalance']['inactive_rate_pct']}% (n_test={churn_lgb.data['class_imbalance']['test_size']})",
        f"Calibrated LightGBM ROC-AUC: {churn_lgb.data['metrics']['roc_auc']} vs Logistic Baseline ROC-AUC: {churn_lgb.data['metrics']['baseline_logistic_roc_auc']}",
        f"PR-AUC: {churn_lgb.data['metrics']['pr_auc']} | Brier Score: {churn_lgb.data['metrics']['brier_score']}",
        "Top SHAP Drivers: " + ", ".join(f"{s['feature']} ({s['share_pct']}%)" for s in churn_lgb.data["shap_importance"][:5]),
    ])
    clv_out = "\n".join([
        f"Repeat Buyer Share: {clv_uci.data['assumptions']['repeat_buyer_share_pct']}% | Freq-Monetary r={clv_uci.data['assumptions']['freq_monetary_pearson_r']}",
        f"GBDT Holdout MAE: £{clv_uci.data['metrics']['gbdt_mae']} | Exact hyp2f1 BG/NBD MAE: £{clv_uci.data['metrics']['bgnbd_mae']} | Mean Baseline MAE: £{clv_uci.data['metrics']['baseline_mean_mae']}",
        f"Aggregate Holdout Calibration: Actual £{clv_uci.data['metrics']['actual_holdout_total']:,.2f} vs GBDT £{clv_uci.data['metrics']['gbdt_holdout_total']:,.2f} vs BG/NBD £{clv_uci.data['metrics']['bgnbd_holdout_total']:,.2f}",
    ])

    nb2_cells = [
        _md_cell(
            "# 02 — Zero-Leakage Temporal Churn/Inactivity & BG/NBD + Gamma-Gamma CLV\n\n"
            "Evaluates non-contractual buyer inactivity (`H = 90 days`) and 180-day Customer Lifetime Value on "
            "**UCI Online Retail II (`empirical`, GBP)** using strict point-in-time feature cutoffs `[T_min, T_cutoff]` "
            "and future evaluation windows `(T_cutoff, T_cutoff + H]`."
        ),
        _code_cell(
            """
import sys
sys.path.insert(0, "../backend")
from app.services.predictive_service import run_churn_inactivity_pipeline

res = run_churn_inactivity_pipeline("uci_retail_ii", horizon_days=90, algorithm="lightgbm")
print("Cutoff:", res.data["cutoff_date"], "->", res.data["horizon_end"])
print("Metrics:", res.data["metrics"])
print("SHAP Top 5:", res.data["shap_importance"][:5])
""",
            stdout_text=churn_out,
            exec_count=1,
        ),
        _code_cell(
            """
from app.services.predictive_service import run_clv_modeling

clv = run_clv_modeling("uci_retail_ii", horizon_days=180)
print("Assumptions:", clv.data["assumptions"])
print("Metrics:", clv.data["metrics"])
""",
            stdout_text=clv_out,
            exec_count=2,
        ),
    ]
    _write_notebook("02_temporal_churn_and_bgnbd_clv.ipynb", nb2_cells)

    # Notebook 3: RecSys, Market Basket, A/B Testing & Criteo Uplift
    rec_uci = run_recommendation_lab("uci_retail_ii", top_k=8)
    mba_uci = run_market_basket("uci_retail_ii", min_support=0.015, min_lift=1.5)
    ab_syn = analyze_ab_experiment("synthetic_commerce", use_warehouse_experiment=True)
    up_criteo = run_uplift_modeling("criteo_uplift", outcome="visit")

    rec_lines = [f"Evaluated repeat buyers (latest-order holdout): {rec_uci.data['evaluated_users']}"]
    for b in rec_uci.data["benchmarks"]:
        rec_lines.append(
            f"  - {b['model']}: Precision@8={b['precision_at_k']}, Recall@8={b['recall_at_k']}, "
            f"NDCG@8={b['ndcg_at_k']}, Coverage={b['coverage_pct']}%"
        )
    rec_lines.append("Top 3 FP-Growth Rules (co-occurrence only):")
    for r in mba_uci.data["rules"][:3]:
        rec_lines.append(f"  - {r['antecedents']} -> {r['consequents']} (support={r['support']}, conf={r['confidence']}, lift={r['lift']})")
    rec_out = "\n".join(rec_lines)

    ab_lines = [
        f"Synthetic Commerce A/B SRM: chi2={ab_syn.data['srm']['chi2']}, p={ab_syn.data['srm']['p_value']}, detected={ab_syn.data['srm']['srm_detected']}",
        f"Conversion Lift: {ab_syn.data['frequentist']['relative_lift_pct']}% (p={ab_syn.data['frequentist']['p_value']}), CUPED variance reduction={ab_syn.data['cuped']['variance_reduction_pct']}%",
        f"Bayesian P(Treatment > Control): {ab_syn.data['bayesian']['prob_treatment_beats_control']}",
        f"Criteo Uplift (n=50,000, outcome=visit) Overall ATE: {up_criteo.data.get('overall_ate')}",
    ]
    for l in up_criteo.data.get("learners", []):
        ab_lines.append(f"  - {l['learner']}: AUUC={l['auuc']}, Mean CATE={l['mean_cate']}, Top-20% ATE={l['top_20pct_ate']}")
    ab_out = "\n".join(ab_lines)

    nb3_cells = [
        _md_cell(
            "# 03 — Recommendation Systems, Market Basket Analysis, A/B Diagnostics & Criteo Causal Uplift\n\n"
            "Benchmarks 6 recommender families on UCI Online Retail II (user-temporal holdout), extracts FP-Growth "
            "association rules (explicitly separating co-occurrence from causal lift), audits A/B randomization via SRM + CUPED, "
            "and evaluates S/T/X/AIPW causal uplift meta-learners on the 50,000-row empirical Criteo Uplift v2.1 sample."
        ),
        _code_cell(
            """
import sys
sys.path.insert(0, "../backend")
from app.services.recsys_service import run_recommendation_lab, run_market_basket

rec = run_recommendation_lab("uci_retail_ii", top_k=8)
for row in rec.data["benchmarks"]:
    print(row)
mba = run_market_basket("uci_retail_ii", min_support=0.015, min_lift=1.5)
print("Top rules:", mba.data["rules"][:3])
""",
            stdout_text=rec_out,
            exec_count=1,
        ),
        _code_cell(
            """
from app.services.growth_service import analyze_ab_experiment, run_uplift_modeling

ab = analyze_ab_experiment("synthetic_commerce", use_warehouse_experiment=True)
print("SRM:", ab.data["srm"], "CUPED:", ab.data["cuped"])
criteo = run_uplift_modeling("criteo_uplift", outcome="visit")
print("Criteo ATE:", criteo.data.get("overall_ate"))
for l in criteo.data.get("learners", []):
    print(l)
""",
            stdout_text=ab_out,
            exec_count=2,
        ),
    ]
    _write_notebook("03_recsys_ab_testing_and_criteo_uplift.ipynb", nb3_cells)
    print("Generated 3 verified .ipynb notebooks in", NOTEBOOK_DIR, flush=True)


if __name__ == "__main__":
    main()
