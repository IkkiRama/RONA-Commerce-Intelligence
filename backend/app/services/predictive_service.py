from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from scipy.optimize import minimize
from scipy.special import gammaln, hyp2f1
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    mean_absolute_error,
    root_mean_squared_error,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import lightgbm as lgb
import xgboost as xgb
import shap

from app.schemas import ProvenanceEnvelope
from app.services.feature_store import build_point_in_time_customer_features
from app.services.provenance import build_envelope
from app.warehouse.db import get_dataset_meta


def run_churn_inactivity_pipeline(
    dataset_id: str,
    horizon_days: int = 90,
    algorithm: str = "lightgbm",
) -> ProvenanceEnvelope:
    pit = build_point_in_time_customer_features(dataset_id, horizon_days=horizon_days)
    if not pit.get("supported"):
        return build_envelope(
            dataset_id,
            analytical_grain="customer_at_cutoff",
            sample_size=0,
            methodology_note="Temporal split unavailable.",
            warnings=[pit.get("reason", "Insufficient data")],
            override_provenance="unavailable",
            data={"supported": False, "reason": pit.get("reason")},
        )

    df: pd.DataFrame = pit["frame"]
    feature_cols: list[str] = pit["feature_columns"]
    if len(df) > 25000:
        df = df.sample(n=25000, random_state=42).reset_index(drop=True)

    X = df[feature_cols].astype(float).values
    y = df["is_inactive_next_h"].astype(int).values
    pos_rate = float(np.mean(y))

    if len(np.unique(y)) < 2:
        return build_envelope(
            dataset_id,
            analytical_grain="customer_at_cutoff",
            sample_size=len(df),
            methodology_note="Target has only one class in holdout window.",
            warnings=["All customers share the same future inactivity state in this horizon."],
            data={"supported": False, "reason": "Single-class target in evaluation window."},
        )

    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, np.arange(len(df)), test_size=0.25, stratify=y, random_state=42
    )

    algo = algorithm.lower()
    if algo == "logistic":
        base_est = make_pipeline(StandardScaler(), LogisticRegression(max_iter=600, class_weight="balanced"))
    elif algo == "random_forest":
        base_est = RandomForestClassifier(n_estimators=120, max_depth=8, random_state=42, n_jobs=-1)
    elif algo == "xgboost":
        base_est = xgb.XGBClassifier(n_estimators=120, max_depth=4, learning_rate=0.06, subsample=0.85, eval_metric="logloss", random_state=42)
    else:
        algo = "lightgbm"
        base_est = lgb.LGBMClassifier(n_estimators=120, max_depth=5, learning_rate=0.06, random_state=42, verbose=-1)

    # Compare baseline Logistic vs selected calibrated model on untouched test split
    baseline_lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=600))
    baseline_lr.fit(X_train, y_train)
    base_probs = baseline_lr.predict_proba(X_test)[:, 1]

    cal_model = CalibratedClassifierCV(base_est, method="isotonic", cv=3)
    cal_model.fit(X_train, y_train)
    test_probs = cal_model.predict_proba(X_test)[:, 1]

    # Fit raw base estimator on X_train for SHAP feature attribution
    raw_for_shap = base_est
    raw_for_shap.fit(X_train, y_train)
    shap_importance = []
    try:
        if algo in ("lightgbm", "xgboost", "random_forest"):
            explainer = shap.TreeExplainer(raw_for_shap)
            sv = explainer.shap_values(X_test[:250])
            if isinstance(sv, list):
                sv = sv[1]
            if sv.ndim == 3:
                sv = sv[:, :, 1]
            mean_abs = np.mean(np.abs(sv), axis=0)
        else:
            coefs = np.abs(raw_for_shap.named_steps["logisticregression"].coef_[0])
            mean_abs = coefs
        total_imp = float(np.sum(mean_abs)) or 1.0
        for cname, imp in sorted(zip(feature_cols, mean_abs), key=lambda t: t[1], reverse=True):
            shap_importance.append({
                "feature": cname,
                "mean_abs_shap": round(float(imp), 4),
                "share_pct": round(float(imp / total_imp * 100.0), 1),
            })
    except Exception:
        shap_importance = [{"feature": c, "mean_abs_shap": 0.0, "share_pct": 0.0} for c in feature_cols]

    # Calibration curve
    prob_true, prob_pred = calibration_curve(y_test, test_probs, n_bins=8, strategy="quantile")
    cal_curve = [
        {"mean_predicted": round(float(pp), 4), "fraction_positive": round(float(pt), 4)}
        for pt, pp in zip(prob_true, prob_pred)
    ]

    # Kaplan-Meier empirical survival (probability of remaining inactive / not ordering yet across horizon)
    kmf = KaplanMeierFitter()
    kmf.fit(durations=df["time_to_event_days"], event_observed=df["event_observed"])
    km_timeline = [
        {"day": int(round(float(t))), "no_repeat_prob": round(float(p), 4)}
        for t, p in zip(kmf.survival_function_.index[::max(1, len(kmf.survival_function_) // 18)], kmf.survival_function_.iloc[::max(1, len(kmf.survival_function_) // 18), 0])
    ]

    # Top-risk test customers (using calibrated probabilities)
    test_df = df.iloc[idx_test].copy()
    test_df["inactivity_prob"] = np.round(test_probs, 4)
    test_df["risk_band"] = np.where(
        test_df["inactivity_prob"] >= 0.80,
        "High Risk",
        np.where(test_df["inactivity_prob"] >= 0.55, "Elevated", "Active / Low Risk"),
    )
    high_risk = (
        test_df.sort_values(["inactivity_prob", "hist_spend"], ascending=[False, False])
        .head(25)[["pseudo_id", "recency_at_cutoff_days", "hist_orders", "hist_spend", "inactivity_prob", "risk_band"]]
        .round(2)
        .to_dict("records")
    )

    return build_envelope(
        dataset_id,
        analytical_grain="customer_at_cutoff",
        sample_size=len(df),
        methodology_note=(
            f"Strict temporal holdout: features computed <= {pit['cutoff_date']}; "
            f"non-contractual inactivity evaluated on ({pit['cutoff_date']}, {pit['horizon_end']}]. "
            "Temporary inactivity is never equated with confirmed permanent churn."
        ),
        data={
            "supported": True,
            "algorithm": algo,
            "cutoff_date": pit["cutoff_date"],
            "horizon_end": pit["horizon_end"],
            "horizon_days": horizon_days,
            "class_imbalance": {
                "inactive_rate_pct": round(pos_rate * 100.0, 2),
                "active_repeat_rate_pct": round((1.0 - pos_rate) * 100.0, 2),
                "train_size": int(len(y_train)),
                "test_size": int(len(y_test)),
            },
            "metrics": {
                "roc_auc": round(float(roc_auc_score(y_test, test_probs)), 4),
                "pr_auc": round(float(average_precision_score(y_test, test_probs)), 4),
                "brier_score": round(float(brier_score_loss(y_test, test_probs)), 4),
                "baseline_logistic_roc_auc": round(float(roc_auc_score(y_test, base_probs)), 4),
                "baseline_logistic_brier": round(float(brier_score_loss(y_test, base_probs)), 4),
            },
            "calibration_curve": cal_curve,
            "shap_importance": shap_importance,
            "survival_curve": km_timeline,
            "high_risk_customers": high_risk,
        },
    )


def _fit_bgnbd(frequency: np.ndarray, recency: np.ndarray, T: np.ndarray) -> tuple[float, float, float, float]:
    """Fit BG/NBD parameters (r, alpha, a, b) via L-BFGS-B MLE."""
    freq = np.asarray(frequency, dtype=float)
    rec = np.asarray(recency, dtype=float)
    T_arr = np.maximum(np.asarray(T, dtype=float), rec + 1e-6)

    def neg_ll(log_params: np.ndarray) -> float:
        r, alpha, a, b = np.exp(np.clip(log_params, -10.0, 10.0))
        ln_A1 = gammaln(r + freq) - gammaln(r) + r * np.log(alpha)
        ln_A2 = gammaln(a + b) + gammaln(b + freq) - gammaln(b) - gammaln(a + b + freq)
        ln_A3 = -(r + freq) * np.log(alpha + T_arr)
        term1 = np.exp(np.clip(ln_A1 + ln_A2 + ln_A3, -50, 50))

        has_repeat = freq > 0
        term2 = np.zeros_like(freq)
        if np.any(has_repeat):
            f_r = freq[has_repeat]
            rec_r = rec[has_repeat]
            ln_B1 = (
                gammaln(r + f_r)
                - gammaln(r)
                + r * np.log(alpha)
                + np.log(a)
                - np.log(b + f_r - 1.0)
                - (r + f_r) * np.log(alpha + rec_r)
            )
            term2[has_repeat] = np.exp(np.clip(ln_B1, -50, 50))

        ll = np.sum(np.log(np.maximum(term1 + term2, 1e-12)))
        return -float(ll)

    res = minimize(neg_ll, x0=np.log([0.5, 10.0, 0.8, 2.5]), method="L-BFGS-B", bounds=[(-6, 9)] * 4)
    return tuple(float(np.exp(v)) for v in res.x)  # type: ignore[return-value]


def _bgnbd_expected_purchases(t: float, r: float, alpha: float, a: float, b: float, x: np.ndarray, t_x: np.ndarray, T: np.ndarray) -> np.ndarray:
    """Exact Fader-Hardie-Lee conditional expected transactions over future horizon t."""
    z = t / (alpha + T + t)
    hyp = hyp2f1(r + x, b + x, a + b + x - 1.0, z)
    a_minus_1 = np.where(np.abs(a - 1.0) < 1e-6, 1e-6, a - 1.0)
    numer = ((a + b + x - 1.0) / a_minus_1) * (1.0 - ((alpha + T) / (alpha + T + t)) ** (r + x) * hyp)
    denom = 1.0 + (x > 0).astype(float) * (a / np.maximum(b + x - 1.0, 1e-6)) * ((alpha + T) / (alpha + t_x)) ** (r + x)
    return np.maximum(numer / np.maximum(denom, 1e-9), 0.0)


def _fit_gamma_gamma_expected_aov(freq: np.ndarray, mon: np.ndarray) -> np.ndarray:
    """Fit Gamma-Gamma MLE (p, q, v) on repeat buyers and return conditional expected monetary value."""
    mask = (freq > 0) & (mon > 0)
    mean_m = float(np.mean(mon[mon > 0])) if np.any(mon > 0) else 0.0
    if int(np.sum(mask)) < 20:
        return np.where(mon > 0, 0.75 * mon + 0.25 * mean_m, mean_m)

    f_r = freq[mask]
    m_r = mon[mask]

    def neg_ll_gg(log_params: np.ndarray) -> float:
        p, q, v = np.exp(np.clip(log_params, -6.0, 8.0))
        ll = (
            gammaln(p * f_r + q)
            - gammaln(p * f_r)
            - gammaln(q)
            + q * np.log(v)
            + (p * f_r - 1.0) * np.log(m_r)
            + (p * f_r) * np.log(f_r)
            - (p * f_r + q) * np.log(f_r * m_r + v)
        )
        return -float(np.sum(ll))

    res = minimize(neg_ll_gg, x0=np.log([2.0, 3.0, max(mean_m, 1.0)]), method="L-BFGS-B", bounds=[(-4, 8)] * 3)
    p, q, v = (float(np.exp(val)) for val in res.x)
    if q <= 1.01:
        return np.where(mon > 0, 0.75 * mon + 0.25 * mean_m, mean_m)
    # Conditional E[M | p, q, v, x, m_x]
    return np.maximum(((p * v + freq * mon) / np.maximum(p * freq + q - 1.0, 1e-6)) * p, 0.0)


def run_clv_modeling(dataset_id: str, horizon_days: int = 180) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    pit = build_point_in_time_customer_features(dataset_id, horizon_days=horizon_days)
    if not pit.get("supported"):
        return build_envelope(
            dataset_id,
            analytical_grain="customer_at_cutoff",
            sample_size=0,
            methodology_note="Insufficient history for CLV calibration.",
            warnings=[pit.get("reason", "Insufficient time span")],
            override_provenance="unavailable",
            data={"supported": False, "reason": pit.get("reason")},
        )

    df: pd.DataFrame = pit["frame"]
    if len(df) > 20000:
        df = df.sample(n=20000, random_state=42).reset_index(drop=True)

    # BG/NBD inputs: frequency = repeat purchases = hist_orders - 1
    freq = np.maximum(df["hist_orders"].astype(float).values - 1.0, 0.0)
    rec = df["span_T_days"].astype(float).values
    T = df["tenure_at_cutoff_days"].astype(float).values
    mon = df["hist_avg_order"].astype(float).values

    repeat_mask = freq > 0
    repeat_share = float(np.mean(repeat_mask))
    freq_mon_corr = float(np.corrcoef(freq[repeat_mask], mon[repeat_mask])[0, 1]) if np.sum(repeat_mask) > 10 else 0.0
    if np.isnan(freq_mon_corr):
        freq_mon_corr = 0.0

    r, alpha, a, b = _fit_bgnbd(freq, rec, T)
    expected_tx = _bgnbd_expected_purchases(float(horizon_days), r, alpha, a, b, freq, rec, T)

    # Gamma-Gamma MLE empirical Bayes conditional monetary value
    expected_aov = _fit_gamma_gamma_expected_aov(freq, mon)
    bgnbd_pred_spend = np.maximum(expected_tx * expected_aov, 0.0)

    # GBDT holdout baseline vs BG/NBD vs Historical mean
    feat_cols = pit["feature_columns"]
    X = df[feat_cols].astype(float).values
    y_true = df["future_spend"].astype(float).values
    X_tr, X_te, y_tr, y_te, bg_tr, bg_te, idx_tr, idx_te = train_test_split(
        X, y_true, bgnbd_pred_spend, np.arange(len(df)), test_size=0.25, random_state=42
    )
    gbdt = HistGradientBoostingRegressor(max_depth=4, max_iter=120, random_state=42)
    gbdt.fit(X_tr, y_tr)
    gbdt_pred = np.maximum(gbdt.predict(X_te), 0.0)
    hist_baseline = np.full_like(y_te, float(np.mean(y_tr)))

    # Margin-adjusted CLV only when dataset provides empirical/synthetic unit margins
    supports_margins = bool(meta and meta.get("supports_margins"))
    margin_ratio = None
    if supports_margins and df["hist_spend"].sum() > 0:
        margin_ratio = round(float(df["hist_margin"].sum() / df["hist_spend"].sum()), 4)

    # Decile calibration table on test split
    cal_df = pd.DataFrame({"actual": y_te, "bgnbd": bg_te, "gbdt": gbdt_pred})
    cal_df["decile"] = pd.qcut(cal_df["gbdt"].rank(method="first"), q=min(10, max(2, len(cal_df) // 20)), labels=False) + 1
    decile_chart = (
        cal_df.groupby("decile", as_index=False)
        .agg(actual_mean=("actual", "mean"), bgnbd_mean=("bgnbd", "mean"), gbdt_mean=("gbdt", "mean"))
        .round(2)
        .to_dict("records")
    )

    top_df = df.iloc[idx_te].copy()
    top_df["expected_orders_h"] = np.round(_bgnbd_expected_purchases(float(horizon_days), r, alpha, a, b, freq[idx_te], rec[idx_te], T[idx_te]), 2)
    top_df["predicted_gross_clv"] = np.round(gbdt_pred, 2)
    top_df["bgnbd_gross_clv"] = np.round(bg_te, 2)
    top_df["predicted_net_margin_clv"] = np.round(gbdt_pred * margin_ratio, 2) if margin_ratio is not None else None
    top_customers = (
        top_df.sort_values("predicted_gross_clv", ascending=False)
        .head(25)[["pseudo_id", "hist_orders", "hist_spend", "expected_orders_h", "bgnbd_gross_clv", "predicted_gross_clv", "predicted_net_margin_clv"]]
        .round(2)
        .to_dict("records")
    )

    warnings = []
    if abs(freq_mon_corr) > 0.25:
        warnings.append(f"Gamma-Gamma frequency/monetary independence assumption is weakly violated (r={freq_mon_corr:.2f}); interpret GBDT alongside parametric CLV.")
    if repeat_share < 0.10:
        warnings.append(f"Low repeat-buyer share ({repeat_share*100:.1f}%) increases BG/NBD uncertainty.")
    if not supports_margins:
        warnings.append("Profit-based Net CLV is unavailable (no COGS in source); values reflect predicted Gross Merchandise Spend.")

    return build_envelope(
        dataset_id,
        analytical_grain="customer_at_cutoff",
        sample_size=len(df),
        methodology_note=f"BG/NBD + Gamma-Gamma compared with HistGradientBoosting and Historical Mean over {horizon_days}d holdout ({pit['cutoff_date']} -> {pit['horizon_end']}).",
        warnings=warnings,
        data={
            "supported": True,
            "horizon_days": horizon_days,
            "cutoff_date": pit["cutoff_date"],
            "horizon_end": pit["horizon_end"],
            "supports_margin_clv": supports_margins,
            "empirical_margin_ratio": margin_ratio,
            "assumptions": {
                "repeat_buyer_share_pct": round(repeat_share * 100.0, 2),
                "freq_monetary_pearson_r": round(freq_mon_corr, 4),
                "bgnbd_params": {"r": round(r, 4), "alpha": round(alpha, 4), "a": round(a, 4), "b": round(b, 4)},
            },
            "metrics": {
                "bgnbd_mae": round(float(mean_absolute_error(y_te, bg_te)), 2),
                "bgnbd_rmse": round(float(root_mean_squared_error(y_te, bg_te)), 2),
                "gbdt_mae": round(float(mean_absolute_error(y_te, gbdt_pred)), 2),
                "gbdt_rmse": round(float(root_mean_squared_error(y_te, gbdt_pred)), 2),
                "baseline_mean_mae": round(float(mean_absolute_error(y_te, hist_baseline)), 2),
                "actual_holdout_total": round(float(np.sum(y_te)), 2),
                "bgnbd_holdout_total": round(float(np.sum(bg_te)), 2),
                "gbdt_holdout_total": round(float(np.sum(gbdt_pred)), 2),
            },
            "decile_calibration": decile_chart,
            "top_customers": top_customers,
        },
    )
