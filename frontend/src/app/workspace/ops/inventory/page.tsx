"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function InventoryPage() {
  const { datasetId, setDatasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/inventory?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading inventory positions...</div>;
  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Inventory, Safety Stock & Stockout Risk"
        subtitle="Reorder point (ROP), days of supply, and lead-time stockout risk screening."
        moduleColor="var(--pastel-pool)"
      />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <p className="text-xs text-[var(--text-secondary)]">{env.warnings?.[0] || "Stock-on-hand balances are unavailable in this source."}</p>
          <button type="button" onClick={() => setDatasetId("synthetic_commerce")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Switch to Synthetic Commerce Studio
          </button>
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Total Tracked SKUs</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d.total_skus}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">SKUs At / Below Reorder Point</div>
              <div className="font-mono-num mt-1 text-2xl font-bold text-[#C4481B]">{d.at_risk_skus}</div>
            </div>
          </div>

          <EChartBox
            title="Available Stock vs Reorder Point by SKU"
            tableRows={d.items}
            option={{
              legend: { data: ["Available Qty", "Reorder Point"] },
              xAxis: { type: "category", data: d.items.map((i: any) => i.product_name), axisLabel: { rotate: 25, width: 85, overflow: "truncate" } },
              yAxis: { type: "value" },
              series: [
                { name: "Available Qty", type: "bar", data: d.items.map((i: any) => i.available_qty), itemStyle: { color: "#BCE2F3", borderColor: "#124863", borderWidth: 1 } },
                { name: "Reorder Point", type: "line", data: d.items.map((i: any) => i.reorder_point), itemStyle: { color: "#E85C91" } },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Product</th>
                  <th className="px-3 py-2">Available</th>
                  <th className="px-3 py-2">ROP</th>
                  <th className="px-3 py-2">Safety Stock</th>
                  <th className="px-3 py-2">Lead Time (d)</th>
                  <th className="px-3 py-2">Days Supply</th>
                  <th className="px-3 py-2">Stock Value</th>
                  <th className="px-3 py-2">Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.items.map((i: any) => (
                  <tr key={i.product_key}>
                    <td className="px-3 py-2 font-sans font-semibold">{i.product_name}</td>
                    <td className="px-3 py-2">{i.available_qty}</td>
                    <td className="px-3 py-2">{i.reorder_point}</td>
                    <td className="px-3 py-2">{i.safety_stock}</td>
                    <td className="px-3 py-2">{i.lead_time_days}</td>
                    <td className="px-3 py-2">{i.days_of_supply}</td>
                    <td className="px-3 py-2">{formatMoney(i.inventory_value, env.currency)}</td>
                    <td className="px-3 py-2 font-sans font-semibold">{i.stockout_risk}</td>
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
