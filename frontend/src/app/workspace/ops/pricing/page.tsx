"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function PricingIntelligencePage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [priceDeltaPct, setPriceDeltaPct] = useState(10);
  const [marginPct, setMarginPct] = useState(35);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/pricing?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  const d = env?.data;
  const tiers = d?.category_tiers || [];
  const disp = d?.sku_price_dispersion || [];

  // Break-even volume change formula: -delta_p / (margin + delta_p)
  const dp = priceDeltaPct / 100;
  const gm = marginPct / 100;
  const denom = gm + dp;
  const breakEvenVolPct = denom > 0.01 ? ((-dp / denom) * 100).toFixed(1) : "Not viable";

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Pricing Intelligence & Margin Break-Even"
        subtitle="Empirical category price bands (P10/Median/P90), SKU unit-price dispersion, and simulated price-change break-even thresholds."
        moduleColor="var(--pastel-pool)"
      />

      {/* Interactive Price-Margin Break-Even Calculator */}
      <div className="rona-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold">Price Change Profit Break-Even Calculator (Arithmetic Identity)</h2>
          <span className="font-mono-num text-xs text-[var(--text-secondary)]">
            Observational Log-Log Slope: <strong>{d?.observational_log_log_slope ?? "N/A"}</strong> (non-causal)
          </span>
        </div>
        <div className="grid gap-4 sm:grid-cols-3 text-xs">
          <div>
            <label className="block font-semibold">Proposed Price Change (%): {priceDeltaPct > 0 ? `+${priceDeltaPct}` : priceDeltaPct}%</label>
            <input type="range" min={-20} max={25} value={priceDeltaPct} onChange={(e) => setPriceDeltaPct(Number(e.target.value))} className="mt-2 w-full" />
          </div>
          <div>
            <label className="block font-semibold">Current Gross Margin (%): {marginPct}%</label>
            <input type="range" min={10} max={70} value={marginPct} onChange={(e) => setMarginPct(Number(e.target.value))} className="mt-2 w-full" />
          </div>
          <div className="rona-surface-alt rounded-xl p-3 font-mono-num">
            <div className="font-sans text-[11px] text-[var(--text-secondary)]">Break-Even Unit Volume Change</div>
            <div className="mt-1 text-xl font-bold text-[#C4481B]">{breakEvenVolPct}%</div>
          </div>
        </div>
      </div>

      {tiers.length > 0 && (
        <EChartBox
          title="Category Price Architecture (P10 / Median / P90)"
          tableRows={tiers}
          exportName={`${datasetId}_pricing_tiers`}
          option={{
            legend: { data: ["P10 Price", "Median Price", "P90 Price"] },
            xAxis: { type: "category", data: tiers.slice(0, 12).map((t: any) => t.category), axisLabel: { rotate: 20, width: 90, overflow: "truncate" } },
            yAxis: { type: "value" },
            series: [
              { name: "P10 Price", type: "bar", data: tiers.slice(0, 12).map((t: any) => t.p10_price), itemStyle: { color: "#BCE2F3" } },
              { name: "Median Price", type: "bar", data: tiers.slice(0, 12).map((t: any) => t.median_price), itemStyle: { color: "#F47748" } },
              { name: "P90 Price", type: "bar", data: tiers.slice(0, 12).map((t: any) => t.p90_price), itemStyle: { color: "#382A32" } },
            ],
          }}
        />
      )}

      {disp.length > 0 && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <h3 className="text-sm font-bold">SKUs with Highest Historical Unit-Price Dispersion</h3>
          <table className="mt-3 w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Product</th>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2">Min Price</th>
                <th className="px-3 py-2">Median</th>
                <th className="px-3 py-2">Max Price</th>
                <th className="px-3 py-2">Std Dev</th>
                <th className="px-3 py-2">Units</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {disp.map((s: any) => (
                <tr key={s.product_key}>
                  <td className="px-3 py-2 font-sans font-semibold">{s.product_name}</td>
                  <td className="px-3 py-2 font-sans text-[var(--text-secondary)]">{s.category_name}</td>
                  <td className="px-3 py-2">{formatMoney(s.min_price, env?.currency)}</td>
                  <td className="px-3 py-2">{formatMoney(s.median_price, env?.currency)}</td>
                  <td className="px-3 py-2">{formatMoney(s.max_price, env?.currency)}</td>
                  <td className="px-3 py-2 font-bold">{s.std_price}</td>
                  <td className="px-3 py-2">{s.total_units}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
