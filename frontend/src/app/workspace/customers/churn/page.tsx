"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function ChurnPredictionPage() {
  const { datasetId } = useRona();
  const [algo, setAlgo] = useState("lightgbm");
  const [horizon, setHorizon] = useState(90);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiGet<ProvenanceEnvelope>(`/api/v1/ml/churn?dataset_id=${encodeURIComponent(datasetId)}&horizon_days=${horizon}&algorithm=${algo}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, algo, horizon]);

  const d = env?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Non-Contractual Inactivity & Survival Prediction"
        subtitle="Calibrated probability of inactivity over future horizon (T_cutoff, T_cutoff + H] with SHAP risk drivers."
        moduleColor="var(--pastel-lavender)"
      />

      <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div className="flex flex-wrap items-center gap-2">
          {["lightgbm", "xgboost", "random_forest", "logistic"].map((a) => (
            <button
              key={a}
              type="button"
              onClick={() => setAlgo(a)}
              className={`rounded-xl border px-3 py-1.5 text-xs font-semibold ${algo === a ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}
            >
              {a.toUpperCase()}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="font-semibold">Horizon (Days):</span>
          {[30, 60, 90, 120].map((h) => (
            <button key={h} type="button" onClick={() => setHorizon(h)} className={`rounded-lg border px-2.5 py-1 font-mono-num ${horizon === h ? "bg-[#F47748] text-white" : "border-[var(--border-hairline)]"}`}>
              {h}d
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Training calibrated inactivity classifier &amp; computing SHAP attributions...</div>
      ) : !d?.supported ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">{d?.reason || "Inactivity modeling unavailable for this dataset."}</div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">ROC-AUC (Calibrated)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.metrics.roc_auc}</div>
              <div className="text-[11px] text-[var(--text-secondary)]">Logistic baseline: {d.metrics.baseline_logistic_roc_auc}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">PR-AUC</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.metrics.pr_auc}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Brier Score (Calibration)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.metrics.brier_score}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Holdout Inactive Rate</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.class_imbalance.inactive_rate_pct}%</div>
              <div className="text-[11px] text-[var(--text-secondary)]">n_test = {d.class_imbalance.test_size}</div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <EChartBox
              title="SHAP Global Risk Drivers"
              subtitle="Mean |SHAP| contribution to inactivity risk"
              tableRows={d.shap_importance}
              option={{
                xAxis: { type: "value" },
                yAxis: { type: "category", data: [...d.shap_importance].reverse().map((s: any) => s.feature) },
                series: [{ name: "Mean |SHAP|", type: "bar", data: [...d.shap_importance].reverse().map((s: any) => s.mean_abs_shap), itemStyle: { color: "#DCC8FA", borderColor: "#432475", borderWidth: 1 } }],
              }}
            />
            <EChartBox
              title="Probability Calibration Reliability Curve"
              subtitle="Predicted vs observed inactivity frequency"
              tableRows={d.calibration_curve}
              option={{
                xAxis: { type: "value", min: 0, max: 1, name: "Mean Predicted" },
                yAxis: { type: "value", min: 0, max: 1, name: "Observed Fraction" },
                series: [
                  { name: "Calibrated Model", type: "line", data: d.calibration_curve.map((c: any) => [c.mean_predicted, c.fraction_positive]), itemStyle: { color: "#E85C91" } },
                  { name: "Ideal y=x", type: "line", lineStyle: { type: "dashed", color: "#67595C" }, data: [[0, 0], [1, 1]], symbol: "none" },
                ],
              }}
            />
          </div>

          <div className="rona-card rounded-2xl p-5">
            <h3 className="text-sm font-bold">Highest-Risk Test Holdout Customers (Candidates for Controlled Retention Test)</h3>
            <div className="mt-3 max-h-80 overflow-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                  <tr>
                    <th className="px-3 py-2">Pseudo ID</th>
                    <th className="px-3 py-2">Recency (d)</th>
                    <th className="px-3 py-2">Hist Orders</th>
                    <th className="px-3 py-2">Hist Spend</th>
                    <th className="px-3 py-2">Inactivity Prob</th>
                    <th className="px-3 py-2">Band</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                  {(d.high_risk_customers || []).map((c: any) => (
                    <tr key={c.pseudo_id}>
                      <td className="px-3 py-2">{c.pseudo_id}</td>
                      <td className="px-3 py-2">{c.recency_at_cutoff_days}</td>
                      <td className="px-3 py-2">{c.hist_orders}</td>
                      <td className="px-3 py-2">{formatMoney(c.hist_spend, env?.currency)}</td>
                      <td className="px-3 py-2 font-bold">{(c.inactivity_prob * 100).toFixed(1)}%</td>
                      <td className="px-3 py-2 font-sans">{c.risk_band}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
