"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, formatNum, ProvenanceEnvelope } from "@/lib/api";

const SEG_COLORS = ["#F47748", "#E85C91", "#382A32", "#4BA37B", "#7E57C2", "#3B82A6"];

export default function SegmentationPage() {
  const { datasetId } = useRona();
  const [algo, setAlgo] = useState("kmeans");
  const [k, setK] = useState(4);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    apiGet<ProvenanceEnvelope>(`/api/v1/customers/segments?dataset_id=${encodeURIComponent(datasetId)}&algorithm=${algo}&n_clusters=${k}`)
      .then((res) => {
        if (!cancelled) setEnv(res);
      })
      .catch(() => {
        if (!cancelled) setEnv(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [datasetId, algo, k]);

  const d = env?.data;
  const profiles = d?.profiles || [];
  const scatter = d?.scatter || [];

  const groupedSeries = profiles.map((p: any, idx: number) => ({
    name: p.segment_name,
    type: "scatter",
    symbolSize: 8,
    itemStyle: { color: SEG_COLORS[idx % SEG_COLORS.length], opacity: 0.85 },
    data: scatter
      .filter((pt: any) => pt.segment_name === p.segment_name)
      .map((pt: any) => [pt.pca_1, pt.pca_2, pt.pseudo_id, pt.recency_days, pt.frequency, pt.monetary]),
  }));

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Customer Segmentation & Clustering Diagnostics"
        subtitle="RFM, K-Means, GMM, Hierarchical & DBSCAN clustering with data-driven centroid label ranking."
        moduleColor="var(--pastel-peach)"
      />

      <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: "kmeans", label: "K-Means" },
            { id: "rfm", label: "RFM Quantiles" },
            { id: "gmm", label: "Gaussian Mixture" },
            { id: "hierarchical", label: "Hierarchical" },
            { id: "dbscan", label: "DBSCAN" },
          ].map((a) => (
            <button
              key={a.id}
              type="button"
              onClick={() => setAlgo(a.id)}
              className={`rounded-xl border px-3 py-1.5 text-xs font-semibold ${algo === a.id ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}
            >
              {a.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3 text-xs">
          <label className="font-semibold">Clusters (K): {k}</label>
          <input type="range" min={2} max={6} value={k} onChange={(e) => setK(Number(e.target.value))} disabled={algo === "dbscan" || algo === "rfm"} />
        </div>
      </div>

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Fitting clustering algorithm &amp; computing stability metrics...</div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Silhouette Score (higher = better separation)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d?.metrics?.silhouette_score ?? "—"}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Davies–Bouldin Index (lower = tighter clusters)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d?.metrics?.davies_bouldin_index ?? "—"}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="text-xs text-[var(--text-secondary)]">Bootstrap Stability (ARI)</div>
              <div className="font-mono-num mt-1 text-2xl font-bold">{d?.metrics?.stability_ari ?? "N/A"}</div>
            </div>
          </div>

          <EChartBox
            title="2D PCA Projection of Customer RFM Feature Space"
            subtitle={`Explained variance: ${((d?.metrics?.pca_explained_variance?.[0] ?? 0) * 100).toFixed(1)}% + ${((d?.metrics?.pca_explained_variance?.[1] ?? 0) * 100).toFixed(1)}%`}
            tableRows={scatter}
            exportName={`${datasetId}_segments_pca`}
            option={{
              tooltip: {
                trigger: "item",
                formatter: (p: any) =>
                  `${p.seriesName}<br/>${p.data[2]}<br/>Recency: ${p.data[3]}d · Freq: ${p.data[4]} · Spend: ${p.data[5]}`,
              },
              legend: { top: 0 },
              xAxis: { type: "value", name: "PCA 1" },
              yAxis: { type: "value", name: "PCA 2" },
              series: groupedSeries,
            }}
          />

          <div className="rona-card rounded-2xl p-5">
            <h3 className="text-sm font-bold">Empirical Segment Profiles</h3>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                  <tr>
                    <th className="px-3 py-2">Segment Label</th>
                    <th className="px-3 py-2">Customers</th>
                    <th className="px-3 py-2">Buyer %</th>
                    <th className="px-3 py-2">Revenue %</th>
                    <th className="px-3 py-2">Avg Recency (d)</th>
                    <th className="px-3 py-2">Avg Frequency</th>
                    <th className="px-3 py-2">Avg Spend</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                  {profiles.map((p: any) => (
                    <tr key={p.cluster_id}>
                      <td className="px-3 py-2 font-sans font-bold">{p.segment_name}</td>
                      <td className="px-3 py-2">{formatNum(p.customers)}</td>
                      <td className="px-3 py-2">{p.customer_share_pct}%</td>
                      <td className="px-3 py-2">{p.revenue_share_pct}%</td>
                      <td className="px-3 py-2">{p.avg_recency}</td>
                      <td className="px-3 py-2">{p.avg_frequency}</td>
                      <td className="px-3 py-2">{formatMoney(p.avg_monetary, env?.currency)}</td>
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
