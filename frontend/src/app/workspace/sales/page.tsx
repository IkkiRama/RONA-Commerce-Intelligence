"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function SalesIntelligencePage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/bi/sales?dataset_id=${encodeURIComponent(datasetId)}`).then(setEnv).catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading sales decomposition...</div>;

  const d = env.data;
  const daily = d.daily_series || [];
  const pareto = d.pareto_curve || [];
  const dow = d.seasonality_dow || [];
  const regions = d.regional_breakdown || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Sales Intelligence"
        subtitle={`Pareto concentration: ${d.pareto_summary?.skus_driving_80pct ?? 0} of ${d.pareto_summary?.total_skus ?? 0} SKUs (${d.pareto_summary?.share_of_skus_pct ?? 0}%) drive 80% of merchandise value.`}
        moduleColor="var(--pastel-butter)"
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <EChartBox
          title="Daily Net Merchandise Sales (Latest 180 Days)"
          subtitle="Spikes with |MAD Z-Score| >= 3.5 flagged in anomaly table"
          tableRows={daily}
          exportName={`${datasetId}_daily_sales`}
          option={{
            xAxis: { type: "category", data: daily.map((x: any) => x.date) },
            yAxis: { type: "value" },
            series: [{ name: "Sales", type: "line", smooth: true, data: daily.map((x: any) => x.sales), itemStyle: { color: "#F47748" }, areaStyle: { color: "rgba(244,119,72,0.14)" } }],
          }}
        />
        <EChartBox
          title="SKU Pareto Concentration Curve"
          subtitle="Cumulative % of merchandise value by % of active SKUs"
          tableRows={pareto}
          exportName={`${datasetId}_pareto`}
          option={{
            xAxis: { type: "category", data: pareto.map((p: any) => `${p.sku_pct}%`) },
            yAxis: { type: "value", max: 100, name: "%" },
            series: [{ name: "Cumulative Revenue %", type: "line", smooth: true, data: pareto.map((p: any) => p.revenue_pct), itemStyle: { color: "#E85C91" } }],
          }}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <EChartBox
          title="Day-of-Week Seasonality"
          tableRows={dow}
          option={{
            xAxis: { type: "category", data: dow.map((x: any) => x.day_name) },
            yAxis: { type: "value" },
            series: [{ name: "Sales", type: "bar", data: dow.map((x: any) => Number(x.sales || 0).toFixed(2)), itemStyle: { color: "#FFE39A", borderColor: "#5C4305", borderWidth: 1 } }],
          }}
        />
        <EChartBox
          title="Regional Sales Decomposition"
          tableRows={regions}
          option={{
            xAxis: { type: "value" },
            yAxis: { type: "category", data: [...regions].reverse().map((r: any) => r.region_label) },
            series: [{ name: "Sales", type: "bar", data: [...regions].reverse().map((r: any) => Number(r.sales || 0).toFixed(2)), itemStyle: { color: "#BCE2F3", borderColor: "#124863", borderWidth: 1 } }],
          }}
        />
      </div>

      {d.anomalies?.length > 0 && (
        <div className="rona-card rounded-2xl p-5">
          <h3 className="text-sm font-bold">Flagged Daily Sales Outliers (Robust MAD |z| ≥ 3.5)</h3>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Orders</th>
                  <th className="px-3 py-2">Sales</th>
                  <th className="px-3 py-2">Robust Z-Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.anomalies.map((a: any) => (
                  <tr key={a.date}>
                    <td className="px-3 py-2">{a.date}</td>
                    <td className="px-3 py-2">{a.orders}</td>
                    <td className="px-3 py-2">{formatMoney(a.sales, env.currency)}</td>
                    <td className="px-3 py-2 font-bold text-[#C4481B]">{a.robust_z}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
