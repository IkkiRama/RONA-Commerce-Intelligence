"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney } from "@/lib/api";

export default function ModelPerformancePage() {
  const { datasetId } = useRona();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/v1/mlops/performance?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setData)
      .catch(() => setData(null));
  }, [datasetId]);

  if (!data) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Evaluating model performance, PSI/KS drift &amp; out-of-distribution bounds...</div>;

  const feats = data.drift?.features || [];
  const reg = data.registry || [];
  const ood = data.ood || {};

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Model Performance, Drift &amp; OOD Monitor</h1>
        <p className="text-xs text-[var(--text-secondary)]">Champion vs Challenger metrics, Population Stability Index (PSI), Kolmogorov-Smirnov tests, and 99th-percentile tail monitoring.</p>
      </div>

      {ood.supported && (
        <div className="grid gap-4 sm:grid-cols-4 font-mono-num">
          <div className="rona-card rounded-2xl p-4">
            <div className="font-sans text-xs text-[var(--text-secondary)]">Monitored Entities</div>
            <div className="mt-1 text-2xl font-bold">{ood.total_entities}</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="font-sans text-xs text-[var(--text-secondary)]">OOD Tail Buyers (&gt;P99)</div>
            <div className="mt-1 text-2xl font-bold text-[#C4481B]">{ood.tail_customers} ({ood.share_pct}%)</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="font-sans text-xs text-[var(--text-secondary)]">P99 Spend Cutoff</div>
            <div className="mt-1 text-xl font-bold">{formatMoney(ood.spend_p99_threshold, "USD")}</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="font-sans text-xs text-[var(--text-secondary)]">P99 Order Frequency</div>
            <div className="mt-1 text-xl font-bold">{ood.orders_p99_threshold}</div>
          </div>
        </div>
      )}

      {feats.length > 0 && (
        <EChartBox
          title="Feature Drift PSI (Early Cohort vs Recent Cohort)"
          subtitle="PSI >= 0.25 indicates significant distribution shift"
          tableRows={feats}
          exportName={`${datasetId}_psi_drift`}
          option={{
            xAxis: { type: "category", data: feats.map((f: any) => f.feature) },
            yAxis: { type: "value", name: "PSI" },
            series: [{ name: "PSI", type: "bar", data: feats.map((f: any) => f.psi), itemStyle: { color: "#DCC8FA", borderColor: "#432475", borderWidth: 1 } }],
          }}
        />
      )}

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <h2 className="text-sm font-bold">Logged Model Runs ({reg.length})</h2>
        {reg.length === 0 ? (
          <p className="mt-2 text-xs text-[var(--text-secondary)]">Run Churn Prediction or CLV Modeling to log performance runs for {datasetId}.</p>
        ) : (
          <table className="mt-3 w-full text-left text-xs font-mono-num">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Task</th>
                <th className="px-3 py-2">Algorithm</th>
                <th className="px-3 py-2">Version</th>
                <th className="px-3 py-2">Champion</th>
                <th className="px-3 py-2">Metrics</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {reg.map((r: any) => (
                <tr key={r.model_id}>
                  <td className="px-3 py-2 font-sans">{r.task_type}</td>
                  <td className="px-3 py-2">{r.algorithm}</td>
                  <td className="px-3 py-2">{r.version}</td>
                  <td className="px-3 py-2">{r.is_champion ? "Yes" : "Candidate"}</td>
                  <td className="px-3 py-2 text-[11px]">{JSON.stringify(r.metrics)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
