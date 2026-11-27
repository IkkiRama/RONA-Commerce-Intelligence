"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function ForecastingPage() {
  const { datasetId } = useRona();
  const [horizon, setHorizon] = useState(28);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/forecasting?dataset_id=${encodeURIComponent(datasetId)}&horizon_days=${horizon}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId, horizon]);

  const d = env?.data;
  const series = d?.series || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Demand Forecasting & Rolling Benchmark"
        subtitle="Compares Naive, Seasonal Naive, Holt-Winters ETS, LightGBM Lags, and Croston-SBA intermittent estimator."
        moduleColor="var(--pastel-pool)"
      />

      <div className="rona-card flex items-center justify-between rounded-2xl p-4 text-xs">
        <span className="font-semibold">Validation Horizon:</span>
        <div className="flex gap-2">
          {[14, 28, 45].map((h) => (
            <button key={h} type="button" onClick={() => setHorizon(h)} className={`rounded-lg border px-3 py-1 font-mono-num font-semibold ${horizon === h ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
              {h} days
            </button>
          ))}
        </div>
      </div>

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Need at least 35 daily points for rolling forecast validation.</div>
      ) : (
        <>
          <EChartBox
            title="Daily Unit Demand: Actual vs Rolling Out-of-Sample Forecast (95% Interval)"
            tableRows={series}
            exportName={`${datasetId}_forecast`}
            option={{
              legend: { data: ["Actual Units", "Forecast", "Upper 95%", "Lower 95%"] },
              xAxis: { type: "category", data: series.map((s: any) => s.date) },
              yAxis: { type: "value", name: "Units" },
              series: [
                { name: "Actual Units", type: "line", data: series.map((s: any) => s.actual), itemStyle: { color: "#382A32" } },
                { name: "Forecast", type: "line", data: series.map((s: any) => s.forecast), itemStyle: { color: "#F47748" }, lineStyle: { width: 2.5 } },
                { name: "Upper 95%", type: "line", lineStyle: { type: "dashed", color: "#BCE2F3" }, symbol: "none", data: series.map((s: any) => s.upper_95) },
                { name: "Lower 95%", type: "line", lineStyle: { type: "dashed", color: "#BCE2F3" }, symbol: "none", data: series.map((s: any) => s.lower_95) },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-bold">Out-of-Sample Accuracy Benchmark (Holdout {d.horizon_days} Days)</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Model</th>
                  <th className="px-3 py-2">MAE (Units)</th>
                  <th className="px-3 py-2">WAPE %</th>
                  <th className="px-3 py-2">MASE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.benchmarks.map((b: any) => (
                  <tr key={b.model}>
                    <td className="px-3 py-2 font-sans font-semibold">{b.model}</td>
                    <td className="px-3 py-2">{b.mae}</td>
                    <td className="px-3 py-2">{b.wape_pct}%</td>
                    <td className="px-3 py-2 font-bold">{b.mase}</td>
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
