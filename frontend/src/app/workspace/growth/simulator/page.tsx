"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { apiPost, formatMoney } from "@/lib/api";

export default function StrategySimulatorPage() {
  const [customers, setCustomers] = useState(5000);
  const [aov, setAov] = useState(120);
  const [margin, setMargin] = useState(35);
  const [res, setRes] = useState<any>(null);

  const runSim = () => {
    apiPost("/api/v1/growth/simulator", {
      base_customers: customers,
      base_aov: aov,
      gross_margin_pct: margin,
    }).then(setRes);
  };

  useEffect(() => {
    runSim();
  }, []);

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5 space-y-2">
        <div className="flex items-center gap-2.5">
          <h1 className="font-editorial text-2xl font-bold">Business Strategy Monte Carlo Simulator</h1>
          <ProvenanceBadge mode="simulated" />
        </div>
        <p className="text-xs text-[var(--text-secondary)]">
          1,000-draw uncertainty simulation comparing Retention, Cross-Sell, Acquisition, and Reactivation strategies. Explicit model assumptions — never presented as observed outcomes.
        </p>
      </div>

      <div className="rona-card grid gap-4 rounded-2xl p-5 sm:grid-cols-4 text-xs items-end">
        <div>
          <label className="block font-semibold">Eligible Customers</label>
          <input type="number" value={customers} onChange={(e) => setCustomers(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Baseline AOV ($)</label>
          <input type="number" value={aov} onChange={(e) => setAov(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Gross Margin (%)</label>
          <input type="number" value={margin} onChange={(e) => setMargin(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <button type="button" onClick={runSim} className="rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
          Run 1,000 Draws
        </button>
      </div>

      {res && (
        <>
          <EChartBox
            title="Simulated Net Profit P10 / Expected / P90"
            tableRows={res.strategies}
            option={{
              legend: { data: ["P10 Conservative", "Expected Mean", "P90 Upside"] },
              xAxis: { type: "category", data: res.strategies.map((s: any) => s.strategy) },
              yAxis: { type: "value" },
              series: [
                { name: "P10 Conservative", type: "bar", data: res.strategies.map((s: any) => s.profit_p10), itemStyle: { color: "#F7BED5" } },
                { name: "Expected Mean", type: "bar", data: res.strategies.map((s: any) => s.expected_net_profit), itemStyle: { color: "#F47748" } },
                { name: "P90 Upside", type: "bar", data: res.strategies.map((s: any) => s.profit_p90), itemStyle: { color: "#B8EBD1" } },
              ],
            }}
          />

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2">Cost</th>
                  <th className="px-3 py-2">Exp Inc Orders</th>
                  <th className="px-3 py-2">Exp Inc Sales</th>
                  <th className="px-3 py-2">Exp Net Profit</th>
                  <th className="px-3 py-2">Prob Profitable</th>
                  <th className="px-3 py-2">Break-Even Orders</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {res.strategies.map((s: any) => (
                  <tr key={s.strategy}>
                    <td className="px-3 py-2 font-sans font-semibold">{s.strategy}</td>
                    <td className="px-3 py-2">{formatMoney(s.campaign_cost, "USD")}</td>
                    <td className="px-3 py-2">{s.expected_incremental_orders}</td>
                    <td className="px-3 py-2">{formatMoney(s.expected_incremental_sales, "USD")}</td>
                    <td className="px-3 py-2 font-bold">{formatMoney(s.expected_net_profit, "USD")}</td>
                    <td className="px-3 py-2">{s.prob_profitable_pct}%</td>
                    <td className="px-3 py-2">{s.break_even_orders}</td>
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
