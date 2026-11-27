from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
from scipy import optimize, stats
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, train_test_split

from app.schemas import ProvenanceEnvelope
from app.services.customer_service import _load_rfm_dataframe
from app.services.provenance import build_envelope
from app.warehouse.db import fetch_dicts, get_dataset_meta, get_read_conn, get_write_conn

BLOCKED_SENSITIVE_FIELDS = {"race", "religion", "gender", "sex", "ethnicity", "health", "disability", "political_affiliation", "age_group"}


def get_campaign_analytics(dataset_id: str) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT
                c.campaign_id,
                c.campaign_name,
                COALESCE(ch.channel_name, c.channel_key) AS channel_name,
                COALESCE(ch.channel_group, 'Paid') AS channel_group,
                SUM(c.impressions) AS impressions,
                SUM(c.clicks) AS clicks,
                SUM(c.spend) AS spend,
                SUM(c.attributed_orders) AS attributed_orders,
                SUM(c.attributed_gmv) AS attributed_gmv
            FROM fact_campaigns c
            LEFT JOIN dim_channel ch ON ch.dataset_id = c.dataset_id AND ch.channel_key = c.channel_key
            WHERE c.dataset_id = ?
            GROUP BY 1, 2, 3, 4
            ORDER BY spend DESC
            """,
            [dataset_id],
        )
    if not rows:
        return build_envelope(
            dataset_id,
            analytical_grain="campaign_channel",
            sample_size=0,
            methodology_note="Marketing campaign spend and attribution records are not present in this dataset.",
            warnings=["Switch to Synthetic Commerce Studio or configure an authorized ad/CRM connector to inspect ROAS & CAC."],
            override_provenance="unavailable",
            data={"supported": False, "channels": [], "campaigns": []},
        )

    df = pd.DataFrame(rows)
    df["ctr_pct"] = (df["clicks"] / df["impressions"].replace(0, np.nan) * 100).fillna(0).round(2)
    df["cvr_pct"] = (df["attributed_orders"] / df["clicks"].replace(0, np.nan) * 100).fillna(0).round(2)
    df["roas"] = (df["attributed_gmv"] / df["spend"].replace(0, np.nan)).fillna(0).round(2)
    df["cac"] = (df["spend"] / df["attributed_orders"].replace(0, np.nan)).fillna(0).round(2)

    ch = (
        df.groupby(["channel_name", "channel_group"], as_index=False)
        .agg(
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            spend=("spend", "sum"),
            attributed_orders=("attributed_orders", "sum"),
            attributed_gmv=("attributed_gmv", "sum"),
        )
    )
    ch["roas"] = (ch["attributed_gmv"] / ch["spend"].replace(0, np.nan)).fillna(0).round(2)
    ch["cac"] = (ch["spend"] / ch["attributed_orders"].replace(0, np.nan)).fillna(0).round(2)
    ch["ctr_pct"] = (ch["clicks"] / ch["impressions"].replace(0, np.nan) * 100).fillna(0).round(2)

    return build_envelope(
        dataset_id,
        analytical_grain="campaign_and_channel",
        sample_size=int(len(df)),
        methodology_note="Attributed ROAS and CAC reflect last-touch platform attribution, NOT incremental causal lift (see Uplift Modeling for randomized incrementality).",
        warnings=["Attributed conversions may overstate true incrementality due to organic baseline demand."],
        data={"supported": True, "channels": ch.round(2).to_dict("records"), "campaigns": df.head(30).round(2).to_dict("records")},
    )


def evaluate_audience_builder(
    dataset_id: str,
    rules: list[dict[str, Any]],
    logic: str = "AND",
    exclude_rules: list[dict[str, Any]] | None = None,
    save_name: str | None = None,
) -> ProvenanceEnvelope:
    # Enforce responsible personalization guard
    for r in rules + (exclude_rules or []):
        field = str(r.get("field", "")).lower().strip()
        if field in BLOCKED_SENSITIVE_FIELDS:
            raise ValueError(f"Targeting on sensitive attribute '{field}' is prohibited by RONA privacy policy.")

    df = _load_rfm_dataframe(dataset_id)
    if df.empty:
        return build_envelope(dataset_id, analytical_grain="identified_customer", sample_size=0, methodology_note="No identified customers.", data={"matched_count": 0, "preview": []})

    def _apply_rule(frame: pd.DataFrame, rule: dict[str, Any]) -> pd.Series:
        col = str(rule.get("field", "recency_days"))
        op = str(rule.get("op", "<="))
        val = rule.get("value", 0)
        if col not in frame.columns:
            return pd.Series(True, index=frame.index)
        s = frame[col]
        if op in (">", ">=", "<", "<=", "==", "!="):
            num_v = float(val)
            s_num = pd.to_numeric(s, errors="coerce").fillna(0.0)
            if op == ">":
                return s_num > num_v
            if op == ">=":
                return s_num >= num_v
            if op == "<":
                return s_num < num_v
            if op == "<=":
                return s_num <= num_v
            if op == "==":
                return s_num == num_v
            return s_num != num_v
        if op == "equals":
            return s.astype(str).str.lower() == str(val).lower()
        return pd.Series(True, index=frame.index)

    if not rules:
        inc_mask = pd.Series(True, index=df.index)
    else:
        masks = [_apply_rule(df, r) for r in rules]
        inc_mask = masks[0]
        for m in masks[1:]:
            inc_mask = (inc_mask & m) if logic.upper() == "AND" else (inc_mask | m)

    if exclude_rules:
        for er in exclude_rules:
            inc_mask = inc_mask & (~_apply_rule(df, er))

    matched = df[inc_mask].copy()
    matched_n = int(len(matched))
    total_n = int(len(df))

    saved_id = None
    if save_name:
        saved_id = f"AUD-{uuid.uuid4().hex[:8].upper()}"
        with get_write_conn() as conn:
            conn.execute(
                "INSERT INTO saved_audiences VALUES (?, ?, ?, ?, ?, ?)",
                [saved_id, dataset_id, save_name, json.dumps({"logic": logic, "rules": rules, "exclude": exclude_rules or []}), matched_n, datetime.now(timezone.utc).replace(tzinfo=None)],
            )

    with get_read_conn() as conn:
        saved_list = fetch_dicts(conn, "SELECT audience_id, name, estimated_size, created_at FROM saved_audiences WHERE dataset_id = ? ORDER BY created_at DESC LIMIT 15", [dataset_id])
    for item in saved_list:
        if hasattr(item.get("created_at"), "isoformat"):
            item["created_at"] = item["created_at"].isoformat()

    return build_envelope(
        dataset_id,
        analytical_grain="identified_customer",
        sample_size=total_n,
        methodology_note="Audience rules evaluate strictly over behavioral/transactional features (RFM, country/state). Sensitive-attribute targeting is blocked.",
        data={
            "matched_count": matched_n,
            "total_eligible": total_n,
            "share_pct": round((matched_n / max(total_n, 1)) * 100.0, 2),
            "avg_monetary": round(float(matched["monetary"].mean()), 2) if matched_n else 0.0,
            "avg_frequency": round(float(matched["frequency"].mean()), 2) if matched_n else 0.0,
            "saved_audience_id": saved_id,
            "saved_audiences": saved_list,
            "preview": matched.sort_values("monetary", ascending=False).head(20)[["pseudo_id", "state", "country", "recency_days", "frequency", "monetary"]].round(2).to_dict("records"),
        },
    )


def compute_sample_size(
    baseline_rate: float,
    mde_relative_pct: float,
    alpha: float = 0.05,
    power: float = 0.80,
    daily_traffic: int = 2000,
) -> dict[str, Any]:
    p1 = max(0.001, min(0.99, baseline_rate))
    p2 = max(0.001, min(0.99, p1 * (1.0 + mde_relative_pct / 100.0)))
    z_alpha = float(stats.norm.ppf(1.0 - alpha / 2.0))
    z_beta = float(stats.norm.ppf(power))
    p_bar = 0.5 * (p1 + p2)
    denom = max((p2 - p1) ** 2, 1e-10)
    n_per_arm = int(np.ceil(((z_alpha * np.sqrt(2 * p_bar * (1 - p_bar)) + z_beta * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2) / denom))
    total_n = n_per_arm * 2
    est_days = round(total_n / max(daily_traffic, 1), 1)
    return {
        "baseline_rate": round(p1, 4),
        "target_rate": round(p2, 4),
        "mde_absolute": round(p2 - p1, 4),
        "n_per_variant": n_per_arm,
        "total_sample_required": total_n,
        "estimated_days": est_days,
    }


def analyze_ab_experiment(
    dataset_id: str,
    *,
    experiment_name: str = "Checkout Offer Test",
    control_n: int | None = None,
    control_conv: int | None = None,
    treatment_n: int | None = None,
    treatment_conv: int | None = None,
    expected_split: float = 0.5,
    alpha: float = 0.05,
    use_warehouse_experiment: bool = True,
) -> ProvenanceEnvelope:
    """Comprehensive Frequentist, SRM, CUPED, Sequential O'Brien-Fleming & Bayesian A/B analyzer."""
    rev_c = None
    rev_t = None
    pre_c = None
    pre_t = None
    source_note = "User-supplied summary counts"

    if use_warehouse_experiment and (control_n is None or treatment_n is None):
        with get_read_conn() as conn:
            rows = fetch_dicts(
                conn,
                """
                SELECT treatment, pre_covariate_x, conversion, revenue
                FROM fact_experiments
                WHERE dataset_id = ?
                LIMIT 25000
                """,
                [dataset_id],
            )
        if rows:
            edf = pd.DataFrame(rows)
            ctrl = edf[edf["treatment"] == 0]
            trt = edf[edf["treatment"] == 1]
            control_n = int(len(ctrl))
            treatment_n = int(len(trt))
            control_conv = int(ctrl["conversion"].sum())
            treatment_conv = int(trt["conversion"].sum())
            rev_c = ctrl["revenue"].astype(float).values
            rev_t = trt["revenue"].astype(float).values
            pre_c = ctrl["pre_covariate_x"].astype(float).values
            pre_t = trt["pre_covariate_x"].astype(float).values
            source_note = f"Warehouse fact_experiments ({dataset_id})"

    n_c = max(int(control_n or 1000), 1)
    n_t = max(int(treatment_n or 1000), 1)
    x_c = max(0, min(int(control_conv or 100), n_c))
    x_t = max(0, min(int(treatment_conv or 125), n_t))

    # 1. Sample Ratio Mismatch (SRM) Pearson Chi-Square
    total_n = n_c + n_t
    exp_t = total_n * expected_split
    exp_c = total_n * (1.0 - expected_split)
    chi2_srm, p_srm = stats.chisquare([n_c, n_t], f_exp=[exp_c, exp_t])
    srm_detected = bool(p_srm < 0.001)

    # 2. Two-Proportion Z-test & Confidence Interval
    p_c = x_c / n_c
    p_t = x_t / n_t
    p_pool = (x_c + x_t) / total_n
    se_pool = np.sqrt(max(p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t), 1e-12))
    z_stat = (p_t - p_c) / se_pool
    p_val_z = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    se_unpooled = np.sqrt(max(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t, 1e-12))
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    diff = p_t - p_c
    ci_low = diff - z_crit * se_unpooled
    ci_high = diff + z_crit * se_unpooled

    # 3. Bayesian Beta-Binomial Posterior (Beta(1,1) uniform prior)
    rng = np.random.default_rng(42)
    post_c = rng.beta(1 + x_c, 1 + n_c - x_c, size=20000)
    post_t = rng.beta(1 + x_t, 1 + n_t - x_t, size=20000)
    post_diff = post_t - post_c
    prob_t_beats_c = float(np.mean(post_diff > 0))
    bayes_ci = [round(float(np.percentile(post_diff, 2.5)), 5), round(float(np.percentile(post_diff, 97.5)), 5)]

    # 4. CUPED Variance Reduction & Welch t-test when unit-level revenue + covariate exist
    cuped_result = None
    if rev_c is not None and rev_t is not None and pre_c is not None and pre_t is not None:
        y_all = np.concatenate([rev_c, rev_t])
        x_all = np.concatenate([pre_c, pre_t])
        var_x = float(np.var(x_all))
        theta = float(np.cov(y_all, x_all)[0, 1] / var_x) if var_x > 1e-9 else 0.0
        x_mean = float(np.mean(x_all))
        y_c_cuped = rev_c - theta * (pre_c - x_mean)
        y_t_cuped = rev_t - theta * (pre_t - x_mean)

        _, p_raw_t = stats.ttest_ind(rev_t, rev_c, equal_var=False)
        _, p_cuped_t = stats.ttest_ind(y_t_cuped, y_c_cuped, equal_var=False)
        var_raw = float(np.var(y_all))
        var_red = (1.0 - float(np.var(np.concatenate([y_c_cuped, y_t_cuped])) / max(var_raw, 1e-9))) * 100.0
        cuped_result = {
            "raw_mean_diff": round(float(np.mean(rev_t) - np.mean(rev_c)), 2),
            "raw_p_value": round(float(p_raw_t), 5),
            "cuped_mean_diff": round(float(np.mean(y_t_cuped) - np.mean(y_c_cuped)), 2),
            "cuped_p_value": round(float(p_cuped_t), 5),
            "variance_reduction_pct": round(max(0.0, var_red), 2),
            "theta": round(theta, 4),
        }

    # 5. Sequential O'Brien-Fleming alpha-spending boundaries across 4 interim looks
    looks = [0.25, 0.50, 0.75, 1.0]
    sequential = []
    for t_frac in looks:
        obf_z = float(stats.norm.ppf(1.0 - alpha / 2.0) / np.sqrt(t_frac))
        sequential.append({
            "information_fraction": t_frac,
            "obf_z_boundary": round(obf_z, 3),
            "observed_z_scaled": round(float(z_stat * np.sqrt(t_frac)), 3),
        })

    # Multiple-testing correction (Bonferroni-Holm over primary + guardrail)
    p_raw_list = [p_val_z, float(p_srm)]
    holm_p = min(1.0, p_val_z * 2.0)

    return build_envelope(
        dataset_id,
        analytical_grain="experiment_unit",
        sample_size=total_n,
        methodology_note=f"Source: {source_note}. Includes Pearson chi-square SRM integrity check, Two-Proportion Z-test, Beta-Binomial Bayesian posterior, CUPED variance reduction, and O'Brien-Fleming sequential boundaries.",
        warnings=(["CRITICAL: Sample Ratio Mismatch detected (p < 0.001). Randomization integrity is compromised!"] if srm_detected else []),
        override_provenance="experimental",
        data={
            "experiment_name": experiment_name,
            "srm": {"chi2": round(float(chi2_srm), 4), "p_value": round(float(p_srm), 6), "srm_detected": srm_detected},
            "control": {"n": n_c, "conversions": x_c, "rate": round(p_c, 5)},
            "treatment": {"n": n_t, "conversions": x_t, "rate": round(p_t, 5)},
            "frequentist": {
                "absolute_lift": round(diff, 5),
                "relative_lift_pct": round((diff / max(p_c, 1e-6)) * 100.0, 2),
                "z_statistic": round(float(z_stat), 4),
                "p_value": round(p_val_z, 6),
                "holm_adjusted_p": round(holm_p, 6),
                "ci_95": [round(float(ci_low), 5), round(float(ci_high), 5)],
                "statistically_significant": bool(p_val_z < alpha and not srm_detected),
            },
            "bayesian": {
                "prob_treatment_beats_control": round(prob_t_beats_c, 4),
                "credible_interval_95": bayes_ci,
            },
            "cuped": cuped_result,
            "sequential_boundaries": sequential,
        },
    )


def run_uplift_modeling(dataset_id: str, outcome: str = "auto") -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    if not meta or not meta.get("supports_uplift"):
        return build_envelope(
            dataset_id,
            analytical_grain="experimental_subject",
            sample_size=0,
            methodology_note="Uplift modeling requires verified randomized treatment/control assignments.",
            warnings=["This dataset contains ordinary observational transactions without randomized treatment assignment. RONA never fabricates treatment groups from transaction logs. Switch to Criteo Uplift or Synthetic Commerce Studio."],
            override_provenance="unavailable",
            data={"supported": False, "learners": [], "qini_curves": {}},
        )

    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT treatment, pre_covariate_x, f0, f1, f2, f3, visit, conversion, revenue, cost
            FROM fact_experiments
            WHERE dataset_id = ?
            LIMIT 50000
            """,
            [dataset_id],
        )
    df = pd.DataFrame(rows)
    feat_cols = ["f0", "f1", "f2", "f3"]
    X = df[feat_cols].fillna(0.0).astype(float).values
    W = df["treatment"].astype(int).values

    conv_positives = int(df["conversion"].sum()) if "conversion" in df.columns else 0
    visit_positives = int(df["visit"].sum()) if "visit" in df.columns else 0
    req_out = outcome.lower().strip()
    if req_out == "visit" and visit_positives >= 20:
        target_outcome = "visit"
    elif req_out == "conversion" and conv_positives >= 10:
        target_outcome = "conversion"
    else:
        target_outcome = "conversion" if conv_positives >= 40 else ("visit" if visit_positives >= 40 else "conversion")

    Y = df[target_outcome].astype(int).values

    X_tr, X_te, W_tr, W_te, Y_tr, Y_te = train_test_split(X, W, Y, test_size=0.30, stratify=W, random_state=42)

    # 1. S-Learner
    s_model = GradientBoostingClassifier(max_depth=3, n_estimators=80, random_state=42)
    s_model.fit(np.column_stack([X_tr, W_tr]), Y_tr)
    tau_s = s_model.predict_proba(np.column_stack([X_te, np.ones(len(X_te))]))[:, 1] - s_model.predict_proba(np.column_stack([X_te, np.zeros(len(X_te))]))[:, 1]

    # 2. T-Learner
    m0 = GradientBoostingClassifier(max_depth=3, n_estimators=80, random_state=42).fit(X_tr[W_tr == 0], Y_tr[W_tr == 0])
    m1 = GradientBoostingClassifier(max_depth=3, n_estimators=80, random_state=42).fit(X_tr[W_tr == 1], Y_tr[W_tr == 1])
    tau_t = m1.predict_proba(X_te)[:, 1] - m0.predict_proba(X_te)[:, 1]

    # 3. X-Learner (propensity weighted cross-imputed CATE)
    d1 = Y_tr[W_tr == 1] - m0.predict_proba(X_tr[W_tr == 1])[:, 1]
    d0 = m1.predict_proba(X_tr[W_tr == 0])[:, 1] - Y_tr[W_tr == 0]
    g1 = GradientBoostingRegressor(max_depth=3, n_estimators=60, random_state=42).fit(X_tr[W_tr == 1], d1)
    g0 = GradientBoostingRegressor(max_depth=3, n_estimators=60, random_state=42).fit(X_tr[W_tr == 0], d0)
    prop = LogisticRegression().fit(X_tr, W_tr).predict_proba(X_te)[:, 1]
    tau_x = prop * g0.predict(X_te) + (1.0 - prop) * g1.predict(X_te)

    # 4. Doubly Robust (AIPW) Learner with 2-fold cross-fitting
    kf = KFold(n_splits=2, shuffle=True, random_state=42)
    pseudo_y = np.zeros(len(X_tr))
    for tr_i, val_i in kf.split(X_tr):
        mu0 = GradientBoostingClassifier(max_depth=3, n_estimators=60, random_state=42).fit(X_tr[tr_i][W_tr[tr_i] == 0], Y_tr[tr_i][W_tr[tr_i] == 0])
        mu1 = GradientBoostingClassifier(max_depth=3, n_estimators=60, random_state=42).fit(X_tr[tr_i][W_tr[tr_i] == 1], Y_tr[tr_i][W_tr[tr_i] == 1])
        e_mod = LogisticRegression().fit(X_tr[tr_i], W_tr[tr_i])
        e_val = np.clip(e_mod.predict_proba(X_tr[val_i])[:, 1], 0.05, 0.95)
        m1_v = mu1.predict_proba(X_tr[val_i])[:, 1]
        m0_v = mu0.predict_proba(X_tr[val_i])[:, 1]
        w_v = W_tr[val_i]
        y_v = Y_tr[val_i]
        pseudo_y[val_i] = (m1_v - m0_v) + w_v * (y_v - m1_v) / e_val - (1 - w_v) * (y_v - m0_v) / (1 - e_val)
    dr_cate = GradientBoostingRegressor(max_depth=3, n_estimators=80, random_state=42).fit(X_tr, pseudo_y)
    tau_dr = dr_cate.predict(X_te)

    def _qini_metrics(tau_hat: np.ndarray) -> tuple[float, list[dict[str, float]]]:
        order = np.argsort(-tau_hat)
        w_ord = W_te[order]
        y_ord = Y_te[order]
        n = len(y_ord)
        overall_ate = float(np.mean(Y_te[W_te == 1]) - np.mean(Y_te[W_te == 0]))
        curve = []
        qini_vals = []
        for frac in np.linspace(0.1, 1.0, 10):
            k_n = max(10, int(frac * n))
            w_sub = w_ord[:k_n]
            y_sub = y_ord[:k_n]
            n_t_k = max(int(np.sum(w_sub == 1)), 1)
            n_c_k = max(int(np.sum(w_sub == 0)), 1)
            inc_k = (float(np.sum(y_sub[w_sub == 1])) / n_t_k - float(np.sum(y_sub[w_sub == 0])) / n_c_k) * k_n
            rand_k = overall_ate * k_n
            qini_vals.append(inc_k - rand_k)
            curve.append({
                "targeted_pct": round(float(frac * 100), 0),
                "incremental_conversions": round(float(inc_k), 2),
                "random_baseline": round(float(rand_k), 2),
            })
        auuc = round(float(np.trapezoid([c["incremental_conversions"] for c in curve], dx=0.1)), 2)
        return auuc, curve

    learners = []
    qini_series = {}
    for name, tau in [("S-Learner", tau_s), ("T-Learner", tau_t), ("X-Learner", tau_x), ("Doubly Robust (AIPW)", tau_dr)]:
        auuc, curve = _qini_metrics(tau)
        qini_series[name] = curve
        learners.append({
            "learner": name,
            "auuc": auuc,
            "mean_cate": round(float(np.mean(tau)), 5),
            "std_cate": round(float(np.std(tau)), 5),
            "top_20pct_ate": round(float(np.mean(Y_te[np.argsort(-tau)[: int(0.2 * len(tau))]][W_te[np.argsort(-tau)[: int(0.2 * len(tau))]] == 1]) - np.mean(Y_te[np.argsort(-tau)[: int(0.2 * len(tau))]][W_te[np.argsort(-tau)[: int(0.2 * len(tau))]] == 0])), 4),
        })

    return build_envelope(
        dataset_id,
        analytical_grain="randomized_experiment_subject",
        sample_size=len(df),
        methodology_note="Evaluates S/T/X and Doubly Robust (AIPW) CATE estimators on 30% holdout. Conceptual segments (Persuadables, Sure Things, Lost Causes, Sleeping Dogs) reflect conditional expectation differences, not observable individual counterfactuals.",
        override_provenance="experimental" if meta["provenance_mode"] != "synthetic" else "synthetic",
        data={
            "supported": True,
            "target_outcome": target_outcome,
            "available_outcomes": ["conversion", "visit"] if visit_positives >= 20 else ["conversion"],
            "overall_ate": round(float(np.mean(Y_te[W_te == 1]) - np.mean(Y_te[W_te == 0])), 5),
            "learners": sorted(learners, key=lambda x: x["auuc"], reverse=True),
            "qini_curves": qini_series,
        },
    )


def optimize_promotion_budget(
    total_budget: float = 10000.0,
    max_discount_pct: float = 25.0,
    min_margin_pct: float = 18.0,
) -> dict[str, Any]:
    """Constrained SLSQP budget & discount optimizer across 4 customer response tiers."""
    tiers = [
        {"tier": "High-Propensity Persuadables", "base_conv": 0.08, "elasticity": 0.45, "aov": 180.0, "gross_margin": 0.42},
        {"tier": "Loyal Repeaters", "base_conv": 0.24, "elasticity": 0.14, "aov": 240.0, "gross_margin": 0.45},
        {"tier": "At-Risk Reactivation", "base_conv": 0.05, "elasticity": 0.55, "aov": 160.0, "gross_margin": 0.38},
        {"tier": "Price-Sensitive Explorers", "base_conv": 0.04, "elasticity": 0.65, "aov": 115.0, "gross_margin": 0.36},
    ]

    # Decision vars: [b0..b3 budget shares, d0..d3 discount fractions]
    def neg_profit(x: np.ndarray) -> float:
        budgets = x[:4] * total_budget
        discounts = x[4:]
        profit = 0.0
        for i, t in enumerate(tiers):
            reach = budgets[i] / 2.5
            inc_conv = t["base_conv"] * (t["elasticity"] * (discounts[i] / 0.10))
            inc_orders = reach * inc_conv
            net_margin_rate = t["gross_margin"] - discounts[i]
            profit += inc_orders * t["aov"] * net_margin_rate - budgets[i]
        return -float(profit)

    max_d = max(0.05, min(max_discount_pct / 100.0, 0.32))
    bounds = [(0.05, 0.70)] * 4 + [(0.03, min(max_d, t["gross_margin"] - min_margin_pct / 100.0)) for t in tiers]
    cons = {"type": "eq", "fun": lambda x: np.sum(x[:4]) - 1.0}
    x0 = np.array([0.25, 0.25, 0.25, 0.25, 0.10, 0.06, 0.12, 0.14])
    res = optimize.minimize(neg_profit, x0, method="SLSQP", bounds=bounds, constraints=cons)

    allocs = []
    tot_orders = 0.0
    tot_profit = 0.0
    for i, t in enumerate(tiers):
        b_amt = float(res.x[i] * total_budget)
        disc = float(res.x[4 + i])
        reach = b_amt / 2.5
        inc_orders = reach * t["base_conv"] * (t["elasticity"] * (disc / 0.10))
        net_profit = inc_orders * t["aov"] * (t["gross_margin"] - disc) - b_amt
        tot_orders += inc_orders
        tot_profit += net_profit
        allocs.append({
            "tier": t["tier"],
            "budget_share_pct": round(float(res.x[i] * 100.0), 1),
            "allocated_budget": round(b_amt, 2),
            "optimal_discount_pct": round(disc * 100.0, 1),
            "expected_incremental_orders": round(float(inc_orders), 1),
            "expected_net_profit": round(float(net_profit), 2),
        })

    return {
        "provenance_mode": "simulated",
        "total_budget": total_budget,
        "expected_total_incremental_orders": round(tot_orders, 1),
        "expected_total_net_profit": round(tot_profit, 2),
        "allocations": allocs,
        "assumption_note": "Simulated parametric response curves constrained by minimum margin floor; validate via A/B holdout before full deployment.",
    }


def simulate_business_strategies(
    base_customers: int = 5000,
    base_aov: float = 120.0,
    gross_margin_pct: float = 35.0,
) -> dict[str, Any]:
    """Compare Retention, Cross-Sell, Acquisition, and Reactivation strategies under Monte Carlo uncertainty."""
    rng = np.random.default_rng(42)
    m_rate = gross_margin_pct / 100.0
    scenarios = [
        ("Retention Loyalty Program", 0.04, 0.012, 18000.0, 0.08),
        ("Market-Basket Cross-Sell", 0.025, 0.009, 9500.0, 0.15),
        ("Paid Customer Acquisition", 0.055, 0.018, 32000.0, 0.0),
        ("90-Day Reactivation Offer", 0.032, 0.011, 12000.0, 0.10),
    ]
    out = []
    for name, mean_lift, std_lift, cost, disc in scenarios:
        draws = np.clip(rng.normal(mean_lift, std_lift, size=1000), 0.0, 0.30)
        inc_orders = base_customers * draws * 1.4
        inc_sales = inc_orders * base_aov
        inc_profit = inc_sales * max(0.05, m_rate - disc) - cost
        out.append({
            "strategy": name,
            "campaign_cost": cost,
            "expected_incremental_orders": round(float(np.mean(inc_orders)), 1),
            "expected_incremental_sales": round(float(np.mean(inc_sales)), 2),
            "expected_net_profit": round(float(np.mean(inc_profit)), 2),
            "profit_p10": round(float(np.percentile(inc_profit, 10)), 2),
            "profit_p90": round(float(np.percentile(inc_profit, 90)), 2),
            "prob_profitable_pct": round(float(np.mean(inc_profit > 0) * 100.0), 1),
            "break_even_orders": round(cost / max(base_aov * max(0.05, m_rate - disc), 1.0), 1),
        })
    return {
        "provenance_mode": "simulated",
        "assumption_note": "1,000-draw Monte Carlo strategy simulation. Assumes user-supplied baseline customers, AOV, and gross margin.",
        "strategies": out,
    }
