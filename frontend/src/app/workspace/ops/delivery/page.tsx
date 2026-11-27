"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function DeliveryPage() {
  const { datasetId, setDatasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/delivery?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading delivery corridors &amp; late-risk model...</div>;
  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Delivery Intelligence & Checkout-Time Late Risk"
        subtitle="Shipping duration corridors and late-delivery risk classifier trained strictly on features known at order placement."
        moduleColor="var(--pastel-pool)"
      />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <p className="text-xs text-[var(--text-secondary)]">{env.warnings?.[0] || "Shipment timestamps are unavailable in this source."}</p>
          <button type="button" onClick={() => setDatasetId("olist_brazil")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Switch to Olist Brazilian E-Commerce (99,441 Orders)
          </button>
        </div>
      ) : (
        <>
          {d.model_metrics && (
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rona-card rounded-2xl p-4">
                <div className="text-xs text-[var(--text-secondary)]">Checkout-Time Classifier ROC-AUC</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">{d.model_metrics.roc_auc}</div>
              </div>
              <div className="rona-card rounded-2xl p-4">
                <div className="text-xs text-[var(--text-secondary)]">Observed Late Rate</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">{d.model_metrics.observed_late_rate_pct}%</div>
              </div>
              <div className="rona-card rounded-2xl p-4">
                <div className="text-xs text-[var(--text-secondary)]">Leakage Safeguard</div>
                <div className="mt-1 text-xs font-semibold">{d.model_metrics.leakage_guard}</div>
              </div>
            </div>
          )}

          <EChartBox
            title="Top Origin → Destination Corridors (Avg Days & Late Rate %)"
            tableRows={d.corridors}
            exportName={`${datasetId}_delivery_corridors`}
            option={{
              legend: { data: ["Avg Delivery Days", "Late Rate %"] },
              xAxis: { type: "category", data: d.corridors.slice(0, 15).map((c: any) => `${c.origin_state}→${c.dest_state}`) },
              yAxis: [
                { type: "value", name: "Days" },
                { type: "value", name: "Late %" },
              ],
              series: [
                { name: "Avg Delivery Days", type: "bar", data: d.corridors.slice(0, 15).map((c: any) => c.avg_days), itemStyle: { color: "#BCE2F3", borderColor: "#124863", borderWidth: 1 } },
                { name: "Late Rate %", type: "line", yAxisIndex: 1, data: d.corridors.slice(0, 15).map((c: any) => c.late_rate_pct), itemStyle: { color: "#E85C91" } },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Corridor</th>
                  <th className="px-3 py-2">Shipments</th>
                  <th className="px-3 py-2">Avg Days</th>
                  <th className="px-3 py-2">Late Rate %</th>
                  <th className="px-3 py-2">Avg Freight</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.corridors.map((c: any, idx: number) => (
                  <tr key={idx}>
                    <td className="px-3 py-2 font-sans font-semibold">{c.origin_state} → {c.dest_state}</td>
                    <td className="px-3 py-2">{c.shipments}</td>
                    <td className="px-3 py-2">{c.avg_days}d</td>
                    <td className="px-3 py-2 font-bold">{c.late_rate_pct}%</td>
                    <td className="px-3 py-2">{formatMoney(c.avg_freight, env.currency)}</td>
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
