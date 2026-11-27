"use client";

import React, { useState } from "react";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiPost } from "@/lib/api";

export default function SyntheticStudioPage() {
  const { setDatasetId, refreshDatasets } = useRona();
  const [seed, setSeed] = useState(42);
  const [nCust, setNCust] = useState(1200);
  const [nDays, setNDays] = useState(365);
  const [churn, setChurn] = useState(0.22);
  const [uplift, setUplift] = useState(0.08);
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const generate = async () => {
    setRunning(true);
    try {
      const res = await apiPost("/api/v1/synthetic/generate", {
        seed,
        n_customers: nCust,
        n_days: nDays,
        churn_hazard: churn,
        uplift_effect: uplift,
      });
      setResult(res);
      await refreshDatasets();
      setDatasetId("synthetic_commerce");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5 space-y-2">
        <div className="flex items-center gap-2.5">
          <h1 className="font-editorial text-2xl font-bold">Synthetic Commerce Studio</h1>
          <ProvenanceBadge mode="synthetic" />
        </div>
        <p className="text-xs text-[var(--text-secondary)]">
          Reproducible relational simulator generating customers, SKUs, margins, clickstream sessions/events, deliveries, bilingual reviews, inventory ledgers, and randomized A/B + uplift experiments.
        </p>
      </div>

      <div className="rona-card grid gap-4 rounded-2xl p-5 sm:grid-cols-3 lg:grid-cols-6 text-xs items-end">
        <div>
          <label className="block font-semibold">Random Seed</label>
          <input type="number" value={seed} onChange={(e) => setSeed(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Customers</label>
          <input type="number" min={100} max={5000} value={nCust} onChange={(e) => setNCust(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Span (Days)</label>
          <input type="number" min={60} max={730} value={nDays} onChange={(e) => setNDays(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Churn Hazard</label>
          <input type="number" step="0.02" min={0.05} max={0.6} value={churn} onChange={(e) => setChurn(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <div>
          <label className="block font-semibold">Uplift Effect</label>
          <input type="number" step="0.01" min={0} max={0.25} value={uplift} onChange={(e) => setUplift(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
        </div>
        <button type="button" onClick={generate} disabled={running} className="rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
          {running ? "Generating..." : "Regenerate Studio"}
        </button>
      </div>

      {result && (
        <div className="rona-card rounded-2xl p-5">
          <h2 className="text-sm font-bold">Realized Generation Summary</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4 font-mono-num text-xs">
            {Object.entries(result).filter(([k]) => k !== "params").map(([k, v]) => (
              <div key={k} className="rona-surface-alt rounded-xl p-3">
                <div className="text-[var(--text-secondary)]">{k}</div>
                <div className="text-lg font-bold">{String(v)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
