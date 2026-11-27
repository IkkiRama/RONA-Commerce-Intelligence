"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function ClvPage() {
  const { datasetId } = useRona();
  const [horizon, setHorizon] = useState(180);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiGet<ProvenanceEnvelope>(`/api/v1/ml/clv?dataset_id=${encodeURIComponent(datasetId)}&horizon_days=${horizon}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, horizon]);

  const d = env?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Customer Lifetime Value (BG/NBD, Gamma-Gamma & GBDT)"
        subtitle="Out-of-time validation separating predicted Gross Merchandise Spend from Profit-based Net CLV."
        moduleColor="var(--pastel-lavender)"
      />

      <div className="rona-card flex items-center justify-between rounded-2xl p-4 text-xs">
        <span className="font-semibold">CLV Prediction Horizon:</span>
        <div className="flex gap-2">
          {[90, 180, 365].map((h) => (
            <button key={h} type="button" onClick={() => setHorizon(h)} className={`rounded-lg border px-3 py-1 font-mono-num font-semibold ${horizon === h ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
              {h} days
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Fitting BG/NBD MLE &amp; Gradient Boosting CLV models...</div>
      ) : !d?.supported ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">{d?.reason || "CLV unavailable for this dataset span."}</div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">GBDT Holdout MAE</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{formatMoney(d.metrics.gbdt_mae, env?.currency)}</div>
              <div className="text-[11px] text-[var(--text-secondary)]">Mean baseline MAE: {formatMoney(d.metrics.baseline_mean_mae, env?.currency)}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">BG/NBD Holdout MAE</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{formatMoney(d.metrics.bgnbd_mae, env?.currency)}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Repeat Buyer Share</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.assumptions.repeat_buyer_share_pct}%</div>
              <div className="text-[11px] text-[var(--text-secondary)]">Freq-Monetary r = {d.assumptions.freq_monetary_pearson_r}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Aggregate Holdout Calibration</div>
              <div className="font-mono-num mt-1 text-lg font-bold">{formatMoney(d.metrics.gbdt_holdout_total, env?.currency)}</div>
              <div className="text-[11px] text-[var(--text-secondary)]">Actual: {formatMoney(d.metrics.actual_holdout_total, env?.currency)}</div>
            </div>
          </div>

          <EChartBox
            title="Decile Calibration: Predicted vs Actual Future Spend"
            tableRows={d.decile_calibration}
            option={{
              legend: { data: ["Actual Mean", "GBDT Mean", "BG/NBD Mean"] },
              xAxis: { type: "category", data: (d.decile_calibration || []).map((x: any) => `D${x.decile}`) },
              yAxis: { type: "value" },
              series: [
                { name: "Actual Mean", type: "bar", data: (d.decile_calibration || []).map((x: any) => x.actual_mean), itemStyle: { color: "#382A32" } },
                { name: "GBDT Mean", type: "line", data: (d.decile_calibration || []).map((x: any) => x.gbdt_mean), itemStyle: { color: "#F47748" } },
                { name: "BG/NBD Mean", type: "line", data: (d.decile_calibration || []).map((x: any) => x.bgnbd_mean), itemStyle: { color: "#E85C91" } },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-bold">Top Predicted Holdout Buyers</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Pseudo ID</th>
                  <th className="px-3 py-2">Hist Orders</th>
                  <th className="px-3 py-2">Hist Spend</th>
                  <th className="px-3 py-2">BG/NBD Exp Orders</th>
                  <th className="px-3 py-2">BG/NBD Gross CLV</th>
                  <th className="px-3 py-2">GBDT Gross CLV</th>
                  <th className="px-3 py-2">Net Margin CLV</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {(d.top_customers || []).map((c: any) => (
                  <tr key={c.pseudo_id}>
                    <td className="px-3 py-2">{c.pseudo_id}</td>
                    <td className="px-3 py-2">{c.hist_orders}</td>
                    <td className="px-3 py-2">{formatMoney(c.hist_spend, env?.currency)}</td>
                    <td className="px-3 py-2">{c.expected_orders_h}</td>
                    <td className="px-3 py-2">{formatMoney(c.bgnbd_gross_clv, env?.currency)}</td>
                    <td className="px-3 py-2 font-bold">{formatMoney(c.predicted_gross_clv, env?.currency)}</td>
                    <td className="px-3 py-2">{c.predicted_net_margin_clv !== null ? formatMoney(c.predicted_net_margin_clv, env?.currency) : "Unavailable"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
