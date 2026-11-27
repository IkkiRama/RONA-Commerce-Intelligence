"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function ProductAffinityPage() {
  const { datasetId } = useRona();
  const [selectedSku, setSelectedSku] = useState<string>("");
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    const q = new URLSearchParams({ dataset_id: datasetId });
    if (selectedSku) q.set("product_key", selectedSku);
    apiGet<ProvenanceEnvelope>(`/api/v1/recsys/affinity?${q.toString()}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId, selectedSku]);

  const d = env?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Product Affinity & Complement Neighborhoods"
        subtitle="Binary order-level cosine similarity across top 250 active SKUs."
        moduleColor="var(--pastel-mint)"
      />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 text-xs text-[var(--text-secondary)]">Insufficient product co-purchase pairs in this dataset.</div>
      ) : (
        <>
          <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4 text-xs">
            <div className="flex items-center gap-2">
              <label htmlFor="aff-sku" className="font-semibold">Anchor Product:</label>
              <select
                id="aff-sku"
                value={d.selected_product?.product_key || ""}
                onChange={(e) => setSelectedSku(e.target.value)}
                className="max-w-md rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5"
              >
                {(d.anchor_products || []).map((p: any) => (
                  <option key={p.product_key} value={p.product_key}>
                    {p.product_name} ({p.orders} orders)
                  </option>
                ))}
              </select>
            </div>
            <span className="text-[var(--text-secondary)]">Category: <strong>{d.selected_product?.category_name}</strong></span>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <EChartBox
                title="SKU Co-Purchase Affinity Graph"
                tableRows={d.neighbors}
                exportName={`${datasetId}_product_affinity`}
                option={{
                  tooltip: { trigger: "item" },
                  series: [
                    {
                      type: "graph",
                      layout: "force",
                      roam: true,
                      label: { show: true, position: "right", fontSize: 10 },
                      force: { repulsion: 260, edgeLength: 100 },
                      data: d.network.nodes.map((n: any) => ({
                        ...n,
                        symbolSize: n.category === 0 ? 24 : 14,
                        itemStyle: { color: n.category === 0 ? "#F47748" : "#4BA37B" },
                      })),
                      links: d.network.links,
                    },
                  ],
                }}
              />
            </div>

            <div className="rona-card rounded-2xl p-5 lg:col-span-6 overflow-x-auto">
              <h3 className="text-sm font-bold">Highest Cosine Affinity Complements</h3>
              <table className="mt-3 w-full text-left text-xs">
                <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                  <tr>
                    <th className="px-3 py-2">Product</th>
                    <th className="px-3 py-2">Category</th>
                    <th className="px-3 py-2">Co-Orders</th>
                    <th className="px-3 py-2">Cosine</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                  {(d.neighbors || []).map((n: any) => (
                    <tr key={n.product_key}>
                      <td className="px-3 py-2 font-sans font-semibold">{n.product_name}</td>
                      <td className="px-3 py-2 font-sans text-[var(--text-secondary)]">{n.category_name}</td>
                      <td className="px-3 py-2">{n.co_orders}</td>
                      <td className="px-3 py-2 font-bold text-[#125438] dark:text-[#B8EBD1]">{n.cosine_affinity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
