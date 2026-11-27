"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function NextPurchasePage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/recsys/next-purchase?dataset_id=${encodeURIComponent(datasetId)}&limit=35`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  const preds = env?.data?.predictions || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Next Purchase Timing & Category Prediction"
        subtitle="Hazard-rate inter-purchase cadence model estimating expected days to next order and 30-day repeat probability."
        moduleColor="var(--pastel-mint)"
      />

      {preds.length === 0 ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">No multi-order repeat buyers available in this dataset.</div>
      ) : (
        <>
          <EChartBox
            title="30-Day Repeat Probability vs Historical Order Cadence"
            tableRows={preds}
            exportName={`${datasetId}_next_purchase`}
            option={{
              xAxis: { type: "category", data: preds.slice(0, 20).map((p: any) => p.pseudo_id), axisLabel: { rotate: 30 } },
              yAxis: [
                { type: "value", name: "30d Prob", max: 1 },
                { type: "value", name: "Cadence (d)" },
              ],
              series: [
                { name: "30d Repeat Prob", type: "bar", data: preds.slice(0, 20).map((p: any) => p.repeat_prob_30d), itemStyle: { color: "#4BA37B" } },
                { name: "Mean Cadence (d)", type: "line", yAxisIndex: 1, data: preds.slice(0, 20).map((p: any) => p.mean_cadence_days), itemStyle: { color: "#F47748" } },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Pseudo ID</th>
                  <th className="px-3 py-2">Orders</th>
                  <th className="px-3 py-2">Mean Cadence (d)</th>
                  <th className="px-3 py-2">Days Since Last</th>
                  <th className="px-3 py-2">Expected Next (d)</th>
                  <th className="px-3 py-2">30d Repeat Prob</th>
                  <th className="px-3 py-2">Likely Category</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {preds.map((p: any) => (
                  <tr key={p.pseudo_id}>
                    <td className="px-3 py-2">{p.pseudo_id}</td>
                    <td className="px-3 py-2">{p.order_count}</td>
                    <td className="px-3 py-2">{p.mean_cadence_days}</td>
                    <td className="px-3 py-2">{p.days_since_last}</td>
                    <td className="px-3 py-2 font-bold">{p.expected_days_to_next}</td>
                    <td className="px-3 py-2 font-bold text-[#125438] dark:text-[#B8EBD1]">{(p.repeat_prob_30d * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2 font-sans">{p.likely_next_category}</td>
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
