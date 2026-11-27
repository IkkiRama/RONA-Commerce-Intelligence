"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function CohortsPage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/customers/cohorts?dataset_id=${encodeURIComponent(datasetId)}`).then(setEnv).catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Computing monthly acquisition cohorts...</div>;

  const cohorts = env.data?.cohorts || [];
  const curve = env.data?.retention_curve || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Retention & Acquisition Cohorts"
        subtitle="Logo retention and revenue retention curves with strict immature-period separation."
        moduleColor="var(--pastel-mint)"
      />

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-bold">Monthly Acquisition Cohort Retention Heatmap (%)</h2>
          <span className="text-[11px] text-[var(--text-secondary)]">Cells marked &quot;Immature&quot; have not yet elapsed in historical coverage.</span>
        </div>
        <table className="w-full text-center text-xs font-mono-num">
          <thead>
            <tr className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <th className="px-3 py-2 text-left">Cohort</th>
              <th className="px-3 py-2">Size (M0)</th>
              {Array.from({ length: 12 }, (_, i) => (
                <th key={i} className="px-2 py-2">M{i}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {cohorts.map((row: any) => (
              <tr key={row.cohort_month}>
                <td className="px-3 py-2 text-left font-semibold">{row.cohort_month}</td>
                <td className="px-3 py-2">{row.cohort_size}</td>
                {row.cells.map((c: any) => {
                  if (c.status === "immature") {
                    return (
                      <td key={c.offset} className="px-2 py-2 text-[10px] text-[var(--text-secondary)] bg-[var(--bg-secondary)]/50">
                        Immature
                      </td>
                    );
                  }
                  const alpha = Math.min(0.85, Math.max(0.08, (c.retention_pct || 0) / 100));
                  return (
                    <td
                      key={c.offset}
                      style={{
                        backgroundColor: c.offset === 0 ? "var(--pastel-butter)" : `rgba(244, 119, 72, ${alpha})`,
                        color: alpha > 0.5 && c.offset > 0 ? "#FFFFFF" : "var(--text-primary)",
                      }}
                      className="px-2 py-2 font-medium"
                    >
                      {c.retention_pct?.toFixed(1)}%
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <EChartBox
        title="Average Logo vs Revenue Retention Curve (M0–M11)"
        tableRows={curve}
        exportName={`${datasetId}_retention_curve`}
        option={{
          legend: { data: ["Buyer Retention %", "Revenue Retention %"] },
          xAxis: { type: "category", data: curve.map((c: any) => `M${c.month_offset}`) },
          yAxis: { type: "value", name: "%" },
          series: [
            { name: "Buyer Retention %", type: "line", smooth: true, data: curve.map((c: any) => c.avg_retention_pct), itemStyle: { color: "#F47748" } },
            { name: "Revenue Retention %", type: "line", smooth: true, data: curve.map((c: any) => c.avg_revenue_retention_pct), itemStyle: { color: "#4BA37B" } },
          ],
        }}
      />
    </div>
  );
}
