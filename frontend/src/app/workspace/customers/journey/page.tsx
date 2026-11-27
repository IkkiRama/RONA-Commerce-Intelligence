"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function CustomerJourneyPage() {
  const { datasetId, setDatasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/customers/journey?dataset_id=${encodeURIComponent(datasetId)}`).then(setEnv).catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading event funnel...</div>;

  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner envelope={env} title="Customer Journey & Funnel Analytics" subtitle="Session conversion funnel, cart abandonment, and Sankey flow analysis." moduleColor="var(--pastel-peach)" />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <h2 className="text-base font-bold">Event Telemetry Unavailable on Current Dataset</h2>
          <p className="text-xs text-[var(--text-secondary)]">
            {env.warnings?.[0] || "This dataset only records completed transactions."}
          </p>
          <button
            type="button"
            onClick={() => setDatasetId("synthetic_commerce")}
            className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]"
          >
            Switch to Synthetic Commerce Studio (41,000+ Events)
          </button>
        </div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <EChartBox
              title="Conversion Funnel Progression (Sessions)"
              tableRows={d.funnel}
              option={{
                xAxis: { type: "category", data: d.funnel.map((f: any) => f.step) },
                yAxis: { type: "value" },
                series: [{ name: "Sessions", type: "bar", data: d.funnel.map((f: any) => f.sessions), itemStyle: { color: "#F47748", borderRadius: [6, 6, 0, 0] } }],
              }}
            />

            <EChartBox
              title="Journey Flow & Drop-off Sankey"
              option={{
                tooltip: { trigger: "item" },
                series: [
                  {
                    type: "sankey",
                    emphasis: { focus: "adjacency" },
                    data: d.sankey.nodes,
                    links: d.sankey.links,
                    lineStyle: { color: "gradient", curveness: 0.45 },
                  },
                ],
              }}
            />
          </div>

          <div className="rona-card rounded-2xl p-5">
            <h3 className="text-sm font-bold">Device Session Breakdown</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Device</th>
                  <th className="px-3 py-2">Sessions</th>
                  <th className="px-3 py-2">Converted</th>
                  <th className="px-3 py-2">CVR %</th>
                  <th className="px-3 py-2">Avg Duration (s)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {(d.devices || []).map((dev: any) => (
                  <tr key={dev.device_category}>
                    <td className="px-3 py-2 font-sans font-semibold capitalize">{dev.device_category}</td>
                    <td className="px-3 py-2">{dev.sessions}</td>
                    <td className="px-3 py-2">{dev.converted_sessions}</td>
                    <td className="px-3 py-2">{dev.conversion_rate_pct}%</td>
                    <td className="px-3 py-2">{dev.avg_duration_s}s</td>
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
