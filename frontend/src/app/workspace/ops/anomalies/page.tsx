"use client";

import React, { useEffect, useState } from "react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function AnomaliesPage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/anomalies?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Running MAD Z-score, Isolation Forest &amp; LOF screening...</div>;
  const s = env.data.summary || {};
  const q = env.data.queue || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Transaction Anomaly Review Queue"
        subtitle="Multi-signal consensus screening (MAD Z-score, Isolation Forest, Local Outlier Factor). Flagged items are review candidates, never confirmed fraud."
        moduleColor="var(--pastel-pool)"
      />

      <div className="grid gap-4 sm:grid-cols-4 font-mono-num">
        <div className="rona-card rounded-2xl p-4">
          <div className="font-sans text-xs text-[var(--text-secondary)]">Scanned Orders</div>
          <div className="mt-1 text-2xl font-bold">{s.scanned_orders ?? 0}</div>
        </div>
        <div className="rona-card rounded-2xl p-4">
          <div className="font-sans text-xs text-[var(--text-secondary)]">Isolation Forest Flags</div>
          <div className="mt-1 text-2xl font-bold">{s.isolation_forest_flagged ?? 0}</div>
        </div>
        <div className="rona-card rounded-2xl p-4">
          <div className="font-sans text-xs text-[var(--text-secondary)]">LOF Flags</div>
          <div className="mt-1 text-2xl font-bold">{s.lof_flagged ?? 0}</div>
        </div>
        <div className="rona-card rounded-2xl p-4">
          <div className="font-sans text-xs text-[var(--text-secondary)]">Multi-Signal Consensus</div>
          <div className="mt-1 text-2xl font-bold text-[#C4481B]">{s.multi_signal_consensus ?? 0}</div>
        </div>
      </div>

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">Order ID</th>
              <th className="px-3 py-2">Buyer</th>
              <th className="px-3 py-2">Date</th>
              <th className="px-3 py-2">Items</th>
              <th className="px-3 py-2">Order Value</th>
              <th className="px-3 py-2">MAD Z</th>
              <th className="px-3 py-2">Signals</th>
              <th className="px-3 py-2">ISO Score</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
            {q.map((row: any) => (
              <tr key={row.order_id}>
                <td className="px-3 py-2 font-semibold">{row.order_id}</td>
                <td className="px-3 py-2">{row.pseudo_id}</td>
                <td className="px-3 py-2">{row.order_date}</td>
                <td className="px-3 py-2">{row.item_count}</td>
                <td className="px-3 py-2">{formatMoney(row.net_merchandise_value, env.currency)}</td>
                <td className="px-3 py-2">{row.mad_z}</td>
                <td className="px-3 py-2 font-bold text-[#C4481B]">{row.signals}/3</td>
                <td className="px-3 py-2">{row.anomaly_score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
