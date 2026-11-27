"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function RecommendationLabPage() {
  const { datasetId } = useRona();
  const [customerKey, setCustomerKey] = useState<string>("");
  const [topK, setTopK] = useState(8);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const q = new URLSearchParams({ dataset_id: datasetId, top_k: String(topK) });
    if (customerKey) q.set("customer_key", customerKey);
    apiGet<ProvenanceEnvelope>(`/api/v1/recsys/lab?${q.toString()}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, customerKey, topK]);

  const d = env?.data;
  const benchmarks = d?.benchmarks || [];
  const recs = d?.recommendations || [];
  const sampleCusts = d?.sample_customers || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Recommendation Lab & Temporal Benchmark"
        subtitle="Compares Popularity, Item-Item CF, TF-IDF Content, SVD Matrix Factorization, Sequential Markov, and Hybrid ranking with cold-start fallback."
        moduleColor="var(--pastel-mint)"
      />

      <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="rec-user" className="font-semibold">Target Buyer:</label>
          <select
            id="rec-user"
            value={customerKey}
            onChange={(e) => setCustomerKey(e.target.value)}
            className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num"
          >
            <option value="">Default Active Buyer</option>
            <option value="__COLD_START_NEW_USER__">Simulate Cold-Start Buyer</option>
            {sampleCusts.map((c: any) => (
              <option key={c.customer_key} value={c.customer_key}>{c.pseudo_id}</option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2">
          <span className="font-semibold">Top-K: {topK}</span>
          <input type="range" min={3} max={12} value={topK} onChange={(e) => setTopK(Number(e.target.value))} />
        </div>
      </div>

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Running temporal user-holdout recommendation benchmark...</div>
      ) : !d?.supported ? (
        <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Insufficient user-item interactions for this dataset.</div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="rona-card rounded-2xl p-5 lg:col-span-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold">Top-{d.k} Recommendations</h2>
                <span className="rounded-full bg-[var(--pastel-mint)] px-2.5 py-0.5 text-[10px] font-bold text-[var(--pastel-mint-ink)]">
                  {d.is_cold_start ? "Cold-Start Fallback" : "Personalized Hybrid"}
                </span>
              </div>
              <ul className="space-y-2 text-xs">
                {recs.map((r: any) => (
                  <li key={r.product_key} className="rona-surface-alt flex items-start justify-between gap-2 rounded-xl p-3">
                    <div>
                      <div className="font-semibold">#{r.rank} · {r.product_name}</div>
                      <div className="text-[11px] text-[var(--text-secondary)]">{r.category_name} · {r.reason}</div>
                    </div>
                    <span className="font-mono-num font-bold text-[#C4481B]">{r.score}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="lg:col-span-7">
              <EChartBox
                title={`Model Benchmark (Temporal Holdout n=${d.evaluated_users} repeat buyers)`}
                subtitle="NDCG@K and Recall@K without future interaction leakage"
                tableRows={benchmarks}
                exportName={`${datasetId}_recsys_benchmark`}
                option={{
                  legend: { data: ["NDCG@K", "Recall@K", "Precision@K"] },
                  xAxis: { type: "category", data: benchmarks.map((b: any) => b.model) },
                  yAxis: { type: "value" },
                  series: [
                    { name: "NDCG@K", type: "bar", data: benchmarks.map((b: any) => b.ndcg_at_k), itemStyle: { color: "#F47748" } },
                    { name: "Recall@K", type: "bar", data: benchmarks.map((b: any) => b.recall_at_k), itemStyle: { color: "#4BA37B" } },
                    { name: "Precision@K", type: "bar", data: benchmarks.map((b: any) => b.precision_at_k), itemStyle: { color: "#7E57C2" } },
                  ],
                }}
              />
            </div>
          </div>

          <div className="rona-card rounded-2xl p-5 overflow-x-auto">
            <h3 className="text-sm font-bold">Full Accuracy, Coverage, Diversity &amp; Novelty Matrix</h3>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Model</th>
                  <th className="px-3 py-2">Precision@{d.k}</th>
                  <th className="px-3 py-2">Recall@{d.k}</th>
                  <th className="px-3 py-2">NDCG@{d.k}</th>
                  <th className="px-3 py-2">MAP@{d.k}</th>
                  <th className="px-3 py-2">Coverage %</th>
                  <th className="px-3 py-2">Diversity</th>
                  <th className="px-3 py-2">Novelty</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {benchmarks.map((b: any) => (
                  <tr key={b.model}>
                    <td className="px-3 py-2 font-sans font-semibold">{b.model}</td>
                    <td className="px-3 py-2">{b.precision_at_k}</td>
                    <td className="px-3 py-2">{b.recall_at_k}</td>
                    <td className="px-3 py-2 font-bold">{b.ndcg_at_k}</td>
                    <td className="px-3 py-2">{b.map_at_k}</td>
                    <td className="px-3 py-2">{b.coverage_pct}%</td>
                    <td className="px-3 py-2">{b.diversity}</td>
                    <td className="px-3 py-2">{b.novelty}</td>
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
