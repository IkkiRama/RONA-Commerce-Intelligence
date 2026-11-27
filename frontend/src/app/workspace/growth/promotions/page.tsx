"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { apiPost, formatMoney } from "@/lib/api";

export default function PromotionOptimizationPage() {
  const [budget, setBudget] = useState(10000);
  const [maxDiscount, setMaxDiscount] = useState(25);
  const [minMargin, setMinMargin] = useState(18);
  const [res, setRes] = useState<any>(null);

  const runOpt = () => {
    apiPost("/api/v1/growth/promotions/optimize", {
      total_budget: budget,
      max_discount_pct: maxDiscount,
      min_margin_pct: minMargin,
    }).then(setRes);
  };

  useEffect(() => {
    runOpt();
  }, []);

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5 space-y-2">
        <div className="flex items-center gap-2.5">
          <h1 className="font-editorial text-2xl font-bold">Constrained Promotion &amp; Budget Optimization</h1>
          <ProvenanceBadge mode="simulated" />
        </div>
        <p className="text-xs text-[var(--text-secondary)]">
          SLSQP constrained nonlinear optimization allocating promotional budget &amp; discount depth subject to gross margin floors.
        </p>
      </div>

      <div className="rona-card grid gap-4 rounded-2xl p-5 sm:grid-cols-4 text-xs items-end">
        <div>
          <label className="block font-semibold">Total Budget ($)</label>
          <input type="number" value={budget} onChange={(e) => setBudget(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Max Discount (%)</label>
          <input type="number" value={maxDiscount} onChange={(e) => setMaxDiscount(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Min Margin Floor (%)</label>
          <input type="number" value={minMargin} onChange={(e) => setMinMargin(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <button type="button" onClick={runOpt} className="rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
          Optimize Allocation
        </button>
      </div>

      {res && (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Expected Incremental Orders (Simulated)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{res.expected_total_incremental_orders}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Expected Incremental Net Profit (Simulated)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{formatMoney(res.expected_total_net_profit, "USD")}</div>
            </div>
          </div>

          <EChartBox
            title="Optimal Budget Allocation & Expected Net Profit by Tier"
            tableRows={res.allocations}
            option={{
              legend: { data: ["Allocated Budget", "Expected Net Profit"] },
              xAxis: { type: "category", data: res.allocations.map((a: any) => a.tier) },
              yAxis: { type: "value" },
              series: [
                { name: "Allocated Budget", type: "bar", data: res.allocations.map((a: any) => a.allocated_budget), itemStyle: { color: "#BCE2F3", borderColor: "#124863", borderWidth: 1 } },
                { name: "Expected Net Profit", type: "bar", data: res.allocations.map((a: any) => a.expected_net_profit), itemStyle: { color: "#F47748" } },
              ],
            }}
          />
        </>
      )}
    </div>
  );
}
