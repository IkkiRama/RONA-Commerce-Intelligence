"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, formatNum, ProvenanceEnvelope } from "@/lib/api";

export default function CampaignsPage() {
  const { datasetId, setDatasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/growth/campaigns?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading campaign attribution metrics...</div>;

  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Campaign & Channel Attribution Analytics"
        subtitle="Channel CAC, attributed ROAS, CTR, and explicit separation from causal incrementality."
        moduleColor="var(--pastel-blush)"
      />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <p className="text-xs text-[var(--text-secondary)]">Campaign spend &amp; ad-click records are not included in {env.dataset_name}.</p>
          <button type="button" onClick={() => setDatasetId("synthetic_commerce")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Switch to Synthetic Commerce Studio
          </button>
        </div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <EChartBox
              title="Channel Spend vs Attributed GMV"
              tableRows={d.channels}
              option={{
                legend: { data: ["Spend", "Attributed GMV"] },
                xAxis: { type: "category", data: d.channels.map((c: any) => c.channel_name) },
                yAxis: { type: "value" },
                series: [
                  { name: "Spend", type: "bar", data: d.channels.map((c: any) => c.spend), itemStyle: { color: "#E85C91" } },
                  { name: "Attributed GMV", type: "bar", data: d.channels.map((c: any) => c.attributed_gmv), itemStyle: { color: "#F47748" } },
                ],
              }}
            />
            <EChartBox
              title="Attributed ROAS by Channel"
              tableRows={d.channels}
              option={{
                xAxis: { type: "category", data: d.channels.map((c: any) => c.channel_name) },
                yAxis: { type: "value", name: "ROAS ×" },
                series: [{ name: "ROAS", type: "bar", data: d.channels.map((c: any) => c.roas), itemStyle: { color: "#B8EBD1", borderColor: "#125438", borderWidth: 1 } }],
              }}
            />
          </div>

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-bold">Channel Performance Summary</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Channel</th>
                  <th className="px-3 py-2">Impressions</th>
                  <th className="px-3 py-2">Clicks</th>
                  <th className="px-3 py-2">CTR %</th>
                  <th className="px-3 py-2">Spend</th>
                  <th className="px-3 py-2">Attr Orders</th>
                  <th className="px-3 py-2">CAC</th>
                  <th className="px-3 py-2">ROAS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.channels.map((c: any) => (
                  <tr key={c.channel_name}>
                    <td className="px-3 py-2 font-sans font-semibold">{c.channel_name}</td>
                    <td className="px-3 py-2">{formatNum(c.impressions)}</td>
                    <td className="px-3 py-2">{formatNum(c.clicks)}</td>
                    <td className="px-3 py-2">{c.ctr_pct}%</td>
                    <td className="px-3 py-2">{formatMoney(c.spend, env.currency)}</td>
                    <td className="px-3 py-2">{formatNum(c.attributed_orders)}</td>
                    <td className="px-3 py-2">{formatMoney(c.cac, env.currency)}</td>
                    <td className="px-3 py-2 font-bold">{c.roas}×</td>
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
