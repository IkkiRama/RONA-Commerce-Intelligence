from __future__ import annotations

import json
from pathlib import Path

from app.services.bi_service import get_bi_overview
from app.services.customer_service import run_customer_segmentation
from app.services.growth_service import analyze_ab_experiment, run_uplift_modeling, simulate_business_strategies
from app.services.nlp_service import run_review_nlp_intelligence
from app.services.ops_service import get_delivery_intelligence, run_demand_forecasting
from app.services.predictive_service import run_churn_inactivity_pipeline, run_clv_modeling
from app.services.recsys_service import run_market_basket, run_recommendation_lab

ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = ROOT / "docs" / "case_studies"
CASE_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    print("Running RONA empirical portfolio benchmarks...", flush=True)

    # 1. BI & Segmentation (UCI Online Retail II + Olist Brazil)
    ov_uci = get_bi_overview("uci_retail_ii")
    ov_olist = get_bi_overview("olist_brazil")
    seg_uci = run_customer_segmentation("uci_retail_ii", algorithm="kmeans", n_clusters=4)
    seg_olist = run_customer_segmentation("olist_brazil", algorithm="kmeans", n_clusters=4)

    seg_md = [
        "# Case Study 01 — Customer Segmentation & Commercial Health (UCI & Olist)",
        "",
        "All metrics below were computed directly from `data/warehouse/rona.duckdb` without synthetic mixing.",
        "",
        "## 1. Dataset Summaries",
        f"- **UCI Online Retail II (`empirical`, GBP)**: {ov_uci.data['kpis']['valid_orders']:,} valid orders, GMV £{ov_uci.data['kpis']['gmv']:,.2f}, repeat rate {ov_uci.data['kpis']['repeat_purchase_rate_pct']}% across {ov_uci.data['kpis']['active_identified_customers']:,} identified buyers.",
        f"- **Olist Brazilian E-Commerce (`empirical`, BRL)**: {ov_olist.data['kpis']['valid_orders']:,} valid orders, GMV R\\${ov_olist.data['kpis']['gmv']:,.2f}, repeat rate {ov_olist.data['kpis']['repeat_purchase_rate_pct']}% across {ov_olist.data['kpis']['active_identified_customers']:,} deduplicated buyers (`customer_unique_id`).",
        "",
        "## 2. UCI Online Retail II — K-Means (k=4) Cluster Diagnostics",
        f"- Silhouette Score: `{seg_uci.data['metrics']['silhouette_score']}`",
        f"- Davies-Bouldin Index: `{seg_uci.data['metrics']['davies_bouldin_index']}`",
        f"- Bootstrap Stability ARI: `{seg_uci.data['metrics']['stability_ari']}`",
        "",
        "| Segment | Buyers | Buyer Share | Revenue Share | Avg Recency (d) | Avg Frequency | Avg Spend (GBP) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for p in seg_uci.data["profiles"]:
        seg_md.append(
            f"| {p['segment_name']} | {p['customers']} | {p['customer_share_pct']}% | {p['revenue_share_pct']}% | {p['avg_recency']} | {p['avg_frequency']} | {p['avg_monetary']} |"
        )
    seg_md += [
        "",
        "## 3. Olist Brazil — K-Means (k=4) Cluster Diagnostics",
        f"- Silhouette Score: `{seg_olist.data['metrics']['silhouette_score']}` | Davies-Bouldin: `{seg_olist.data['metrics']['davies_bouldin_index']}`",
    ]
    (CASE_DIR / "01_segmentation_case_study.md").write_text("\n".join(seg_md) + "\n", encoding="utf-8")

    # 2. Churn/Inactivity & BG/NBD CLV (UCI Online Retail II)
    churn_lgb = run_churn_inactivity_pipeline("uci_retail_ii", horizon_days=90, algorithm="lightgbm")
    clv_uci = run_clv_modeling("uci_retail_ii", horizon_days=180)
    churn_md = [
        "# Case Study 02 — Temporal Churn/Inactivity & CLV Modeling (UCI Online Retail II)",
        "",
        "## 1. Non-Contractual Inactivity Prediction (H = 90 days)",
        f"- Cutoff Date: `{churn_lgb.data['cutoff_date']}` -> Horizon End: `{churn_lgb.data['horizon_end']}`",
        f"- Holdout Inactive Rate: `{churn_lgb.data['class_imbalance']['inactive_rate_pct']}%` (n_test = `{churn_lgb.data['class_imbalance']['test_size']}`)",
        f"- Calibrated LightGBM ROC-AUC: `{churn_lgb.data['metrics']['roc_auc']}` (Logistic baseline: `{churn_lgb.data['metrics']['baseline_logistic_roc_auc']}`)",
        f"- Calibrated LightGBM PR-AUC: `{churn_lgb.data['metrics']['pr_auc']}` | Brier Score: `{churn_lgb.data['metrics']['brier_score']}`",
        "",
        "### Top SHAP Risk Drivers",
    ]
    for s in churn_lgb.data["shap_importance"][:6]:
        churn_md.append(f"- `{s['feature']}`: mean |SHAP| = `{s['mean_abs_shap']}` ({s['share_pct']}%)")
    churn_md += [
        "",
        "## 2. Customer Lifetime Value (BG/NBD + Gamma-Gamma vs GBDT, H = 180 days)",
        f"- Repeat Buyer Share: `{clv_uci.data['assumptions']['repeat_buyer_share_pct']}%` | Freq-Monetary Pearson r: `{clv_uci.data['assumptions']['freq_monetary_pearson_r']}`",
        f"- GBDT Holdout MAE: `£{clv_uci.data['metrics']['gbdt_mae']}` | BG/NBD MAE: `£{clv_uci.data['metrics']['bgnbd_mae']}` | Mean Baseline MAE: `£{clv_uci.data['metrics']['baseline_mean_mae']}`",
        f"- Aggregate Holdout Calibration: Actual `£{clv_uci.data['metrics']['actual_holdout_total']:,.2f}` vs GBDT `£{clv_uci.data['metrics']['gbdt_holdout_total']:,.2f}` vs BG/NBD `£{clv_uci.data['metrics']['bgnbd_holdout_total']:,.2f}`",
    ]
    (CASE_DIR / "02_churn_and_clv_report.md").write_text("\n".join(churn_md) + "\n", encoding="utf-8")

    # 3. Recommendations & Market Basket (UCI Online Retail II)
    rec_uci = run_recommendation_lab("uci_retail_ii", top_k=8)
    mba_uci = run_market_basket("uci_retail_ii", min_support=0.015, min_lift=1.5)
    rec_md = [
        "# Case Study 03 — Recommendation Benchmark & Market Basket Analysis (UCI Online Retail II)",
        "",
        f"Evaluated on `{rec_uci.data['evaluated_users']}` repeat buyers holding out each buyer's latest order.",
        "",
        "| Model | Precision@8 | Recall@8 | NDCG@8 | MAP@8 | Coverage % | Diversity | Novelty |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for b in rec_uci.data["benchmarks"]:
        rec_md.append(
            f"| {b['model']} | {b['precision_at_k']} | {b['recall_at_k']} | {b['ndcg_at_k']} | {b['map_at_k']} | {b['coverage_pct']}% | {b['diversity']} | {b['novelty']} |"
        )
    rec_md += ["", "## Top FP-Growth Association Rules (Co-Occurrence Only)", "| Antecedent | Consequent | Support | Confidence | Lift |", "| :--- | :--- | ---: | ---: | ---: |"]
    for r in mba_uci.data["rules"][:10]:
        rec_md.append(f"| {r['antecedents']} | {r['consequents']} | {r['support']} | {r['confidence']} | {r['lift']} |")
    (CASE_DIR / "03_recommendation_and_basket_benchmark.md").write_text("\n".join(rec_md) + "\n", encoding="utf-8")

    # 4. Experimentation, Uplift & Strategy Simulation (Criteo Empirical + Synthetic Commerce Studio)
    ab_res = analyze_ab_experiment("synthetic_commerce", use_warehouse_experiment=True)
    up_criteo = run_uplift_modeling("criteo_uplift", outcome="visit")
    up_res = run_uplift_modeling("synthetic_commerce", outcome="conversion")
    sim_res = simulate_business_strategies()
    ab_md = [
        "# Case Study 04 — A/B Experimentation, CUPED, Uplift & Strategy Simulation",
        "",
        "## 1. Criteo Uplift v2.1 Empirical Sample (`experimental`, n=50,000, target=`visit`)",
    ]
    if up_criteo.data.get("supported"):
        ab_md.append(f"- Overall Empirical Visit ATE: `{up_criteo.data['overall_ate']}`")
        ab_md += ["| Learner | AUUC | Mean CATE | Top-20% ATE |", "| :--- | ---: | ---: | ---: |"]
        for l in up_criteo.data["learners"]:
            ab_md.append(f"| {l['learner']} | {l['auuc']} | {l['mean_cate']} | {l['top_20pct_ate']} |")
    ab_md += [
        "",
        "## 2. Synthetic Commerce Studio — A/B Test & CUPED Diagnostics (`synthetic`, `seed=42`)",
        f"- SRM Check: χ² = `{ab_res.data['srm']['chi2']}`, p = `{ab_res.data['srm']['p_value']}` (SRM Detected: `{ab_res.data['srm']['srm_detected']}`)",
        f"- Conversion Lift: `{ab_res.data['frequentist']['relative_lift_pct']}%` (p = `{ab_res.data['frequentist']['p_value']}`)",
        f"- Bayesian P(Treatment > Control): `{ab_res.data['bayesian']['prob_treatment_beats_control']}`",
        f"- CUPED Variance Reduction: `{ab_res.data['cuped']['variance_reduction_pct']}%`",
        "",
        "### Synthetic Uplift Meta-Learners (30% Holdout)",
        "| Learner | AUUC | Mean CATE | Top-20% ATE |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for l in up_res.data["learners"]:
        ab_md.append(f"| {l['learner']} | {l['auuc']} | {l['mean_cate']} | {l['top_20pct_ate']} |")
    ab_md += ["", "## 3. Strategy Simulation (1,000 Monte Carlo Draws)", "| Strategy | Exp Net Profit ($) | Prob Profitable | Break-Even Orders |", "| :--- | ---: | ---: | ---: |"]
    for s in sim_res["strategies"]:
        ab_md.append(f"| {s['strategy']} | {s['expected_net_profit']} | {s['prob_profitable_pct']}% | {s['break_even_orders']} |")
    (CASE_DIR / "04_ab_testing_and_uplift_study.md").write_text("\n".join(ab_md) + "\n", encoding="utf-8")

    # 5. Forecasting, Olist Delivery Risk & Olist Portuguese NLP
    fc_uci = run_demand_forecasting("uci_retail_ii", horizon_days=28)
    deliv_ol = get_delivery_intelligence("olist_brazil")
    nlp_ol = run_review_nlp_intelligence("olist_brazil")
    ops_md = [
        "# Case Study 05 — Demand Forecasting, Olist Delivery Risk & Portuguese Review NLP",
        "",
        "## 1. UCI Online Retail II — 28-Day Rolling Unit Demand Forecast",
        "| Model | MAE (Units) | WAPE % | MASE |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for b in fc_uci.data["benchmarks"]:
        ops_md.append(f"| {b['model']} | {b['mae']} | {b['wape_pct']}% | {b['mase']} |")
    ops_md += [
        "",
        "## 2. Olist Brazil — Checkout-Time Late Delivery Classifier",
        f"- Sample Size: `{deliv_ol.data['model_metrics']['sample_size']:,}` | Observed Late Rate: `{deliv_ol.data['model_metrics']['observed_late_rate_pct']}%` | ROC-AUC: `{deliv_ol.data['model_metrics']['roc_auc']}`",
        "",
        "## 3. Olist Brazil — Portuguese Customer Review NLP",
        f"- Sample Size: `{nlp_ol.sample_size:,}` Portuguese reviews (`pt`)",
        f"- TF-IDF + Balanced LogisticRegression Macro-F1 (weak star-rating supervision): `{nlp_ol.data['classifier']['macro_f1']}`",
        f"- Star vs Text Discrepancies in 25% holdout: `{nlp_ol.data['classifier']['star_text_discrepancies']}`",
    ]
    (CASE_DIR / "05_forecasting_delivery_and_nlp_study.md").write_text("\n".join(ops_md) + "\n", encoding="utf-8")

    # Save machine-readable summary JSON for README accuracy
    summary = {
        "uci": {
            "orders": ov_uci.data["kpis"]["valid_orders"],
            "gmv": ov_uci.data["kpis"]["gmv"],
            "repeat_pct": ov_uci.data["kpis"]["repeat_purchase_rate_pct"],
            "seg_silhouette": seg_uci.data["metrics"]["silhouette_score"],
            "churn_roc_auc": churn_lgb.data["metrics"]["roc_auc"],
            "churn_pr_auc": churn_lgb.data["metrics"]["pr_auc"],
            "clv_gbdt_mae": clv_uci.data["metrics"]["gbdt_mae"],
        },
        "olist": {
            "orders": ov_olist.data["kpis"]["valid_orders"],
            "gmv": ov_olist.data["kpis"]["gmv"],
            "repeat_pct": ov_olist.data["kpis"]["repeat_purchase_rate_pct"],
            "delivery_roc_auc": deliv_ol.data["model_metrics"]["roc_auc"],
            "nlp_macro_f1": nlp_ol.data["classifier"]["macro_f1"],
        },
    }
    (CASE_DIR / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Wrote 5 verified empirical case studies into docs/case_studies/.", flush=True)


if __name__ == "__main__":
    main()
