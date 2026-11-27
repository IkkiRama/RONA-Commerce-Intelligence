"use client";

import React, { useEffect, useState } from "react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function SellersPage() {
  const { datasetId, setDatasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/sellers?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading marketplace sellers...</div>;
  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Seller Intelligence & Empirical-Bayes Ranking"
        subtitle="Fulfillment punctuality, cancellations, and shrinkage-adjusted customer ratings accounting for sample size."
        moduleColor="var(--pastel-pool)"
      />

      {!d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <p className="text-xs text-[var(--text-secondary)]">This dataset is single-merchant without multi-seller marketplace grain.</p>
          <button type="button" onClick={() => setDatasetId("olist_brazil")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Switch to Olist Brazilian E-Commerce (3,095 Sellers)
          </button>
        </div>
      ) : (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Seller (Pseudo)</th>
                <th className="px-3 py-2">Location</th>
                <th className="px-3 py-2">Orders</th>
                <th className="px-3 py-2">GMV</th>
                <th className="px-3 py-2">Reviews</th>
                <th className="px-3 py-2">Raw Rating</th>
                <th className="px-3 py-2">Bayes Rating</th>
                <th className="px-3 py-2">Punctuality</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {d.sellers.map((s: any) => (
                <tr key={s.seller_key}>
                  <td className="px-3 py-2 font-semibold">{s.seller_pseudo_name}</td>
                  <td className="px-3 py-2 font-sans">{s.city}, {s.state}</td>
                  <td className="px-3 py-2">{s.orders}</td>
                  <td className="px-3 py-2">{formatMoney(s.gmv, env.currency)}</td>
                  <td className="px-3 py-2">{s.reviews}</td>
                  <td className="px-3 py-2">{s.avg_rating ?? "—"}</td>
                  <td className="px-3 py-2 font-bold text-[#125438] dark:text-[#B8EBD1]">{s.bayes_rating}</td>
                  <td className="px-3 py-2">{s.punctuality_pct !== null ? `${s.punctuality_pct}%` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
