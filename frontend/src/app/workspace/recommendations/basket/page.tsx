"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function MarketBasketPage() {
  const { datasetId } = useRona();
  const [minSupport, setMinSupport] = useState(0.015);
  const [minLift, setMinLift] = useState(1.2);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiGet<ProvenanceEnvelope>(`/api/v1/recsys/basket?dataset_id=${encodeURIComponent(datasetId)}&min_support=${minSupport}&min_lift=${minLift}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, minSupport, minLift]);

  const rules = env?.data?.rules || [];
  const network = env?.data?.network || { nodes: [], links: [] };

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Market Basket & Product Affinity Network"
        subtitle="FP-Growth frequent itemsets and association rules across multi-item orders."
        moduleColor="var(--pastel-mint)"
      />

      <div className="rona-card flex flex-wrap items-center gap-6 rounded-2xl p-4 text-xs">
        <div className="flex items-center gap-2">
          <span className="font-semibold">Min Support: {minSupport.toFixed(3)}</span>
          <input type="range" min={0.005} max={0.06} step={0.005} value={minSupport} onChange={(e) => setMinSupport(Number(e.target.value))} />
        </div>
        <div className="flex items-center gap-2">
          <span className="font-semibold">Min Lift: {minLift.toFixed(1)}</span>
          <input type="range" min={1.0} max={4.0} step={0.2} value={minLift} onChange={(e) => setMinLift(Number(e.target.value))} />
        </div>
      </div>

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Mining FP-Growth association rules...</div>
      ) : rules.length === 0 ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">No multi-item rules exceeded the current support/lift thresholds. Try lowering Min Support or switching to UCI Online Retail II / Synthetic Commerce Studio.</div>
      ) : (
        <>
          <EChartBox
            title="Product Co-Occurrence Affinity Network"
            subtitle="Edges weighted by association lift (co-occurrence != causal demand)"
            height={380}
            tableRows={rules}
            exportName={`${datasetId}_basket_rules`}
            option={{
              tooltip: { trigger: "item" },
              series: [
                {
                  type: "graph",
                  layout: "force",
                  roam: true,
                  label: { show: true, position: "right", fontSize: 10 },
                  force: { repulsion: 220, edgeLength: 90 },
                  data: network.nodes.map((n: any) => ({ ...n, symbolSize: 16, itemStyle: { color: "#F47748" } })),
                  links: network.links.map((l: any) => ({ ...l, lineStyle: { width: Math.min(5, Math.max(1, l.lift / 2)), color: "#E85C91", opacity: 0.7 } })),
                },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-bold">Top Association Rules (FP-Growth)</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Antecedent (If Bought)</th>
                  <th className="px-3 py-2">Consequent (Co-Occurs With)</th>
                  <th className="px-3 py-2">Support</th>
                  <th className="px-3 py-2">Confidence</th>
                  <th className="px-3 py-2">Lift</th>
                  <th className="px-3 py-2">Leverage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {rules.map((r: any, idx: number) => (
                  <tr key={idx}>
                    <td className="px-3 py-2 font-sans">{r.antecedents}</td>
                    <td className="px-3 py-2 font-sans font-semibold">{r.consequents}</td>
                    <td className="px-3 py-2">{r.support}</td>
                    <td className="px-3 py-2">{(r.confidence * 100).toFixed(1)}%</td>
                    <td className="px-3 py-2 font-bold text-[#C4481B]">{r.lift}×</td>
                    <td className="px-3 py-2">{r.leverage}</td>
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
