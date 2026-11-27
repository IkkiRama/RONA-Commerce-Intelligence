"use client";

import React, { useEffect, useState } from "react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function Customer360Page() {
  const { datasetId } = useRona();
  const [listEnv, setListEnv] = useState<ProvenanceEnvelope | null>(null);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [detailEnv, setDetailEnv] = useState<ProvenanceEnvelope | null>(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/customers/360?dataset_id=${encodeURIComponent(datasetId)}&limit=50`)
      .then((res) => {
        setListEnv(res);
        const first = res.data?.customers?.[0]?.customer_key;
        if (first) setSelectedKey(first);
      })
      .catch(() => setListEnv(null));
  }, [datasetId]);

  useEffect(() => {
    if (!selectedKey) return;
    apiGet<ProvenanceEnvelope>(`/api/v1/customers/360/${encodeURIComponent(selectedKey)}?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setDetailEnv)
      .catch(() => setDetailEnv(null));
  }, [datasetId, selectedKey]);

  const customers = (listEnv?.data?.customers || []).filter(
    (c: any) => !search || c.pseudo_id.toLowerCase().includes(search.toLowerCase()) || String(c.state).toLowerCase().includes(search.toLowerCase())
  );
  const d = detailEnv?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner envelope={listEnv} title="Customer 360° Story Profiles" subtitle="Pseudonymous buyer profiles, purchase timelines, category preferences, and candidate product recommendations." moduleColor="var(--pastel-peach)" />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Split-Pane Left Directory */}
        <div className="rona-card rounded-2xl p-4 lg:col-span-5 space-y-3">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search pseudo_id or state..."
            className="w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2 text-xs"
          />
          <div className="max-h-[540px] divide-y divide-[var(--border-hairline)] overflow-y-auto">
            {customers.map((c: any) => (
              <button
                key={c.customer_key}
                type="button"
                onClick={() => setSelectedKey(c.customer_key)}
                className={`flex w-full items-center justify-between px-3 py-2.5 text-left text-xs transition-colors ${selectedKey === c.customer_key ? "bg-[var(--pastel-peach)] text-[var(--pastel-peach-ink)] font-semibold rounded-xl" : "hover:bg-[var(--bg-secondary)]"}`}
              >
                <div>
                  <div className="font-mono-num font-bold">{c.pseudo_id}</div>
                  <div className="text-[11px] opacity-80">{c.state}, {c.country} · {c.frequency} orders</div>
                </div>
                <div className="text-right font-mono-num">
                  <div className="font-bold">{formatMoney(c.monetary, listEnv?.currency)}</div>
                  <div className="text-[11px] opacity-80">{c.recency_days}d ago</div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Split-Pane Right Story Drawer */}
        <div className="rona-card rounded-2xl p-5 lg:col-span-7 space-y-5">
          {!d ? (
            <div className="text-xs text-[var(--text-secondary)]">Select a pseudonymous customer profile to inspect their commerce story.</div>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border-hairline)] pb-4">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-widest text-[#C4481B]">Pseudonymous Buyer</span>
                  <h2 className="font-mono-num text-xl font-bold">{d.profile.pseudo_id}</h2>
                  <p className="text-xs text-[var(--text-secondary)]">
                    {d.profile.city ? `${d.profile.city}, ` : ""}{d.profile.state}, {d.profile.country} · Channel: {d.profile.acquisition_channel || "Direct"}
                  </p>
                </div>
                <div className="grid grid-cols-3 gap-3 text-right font-mono-num">
                  <div className="rona-surface-alt rounded-xl px-3 py-2">
                    <div className="text-[10px] text-[var(--text-secondary)]">Orders</div>
                    <div className="text-sm font-bold">{d.summary.valid_orders}</div>
                  </div>
                  <div className="rona-surface-alt rounded-xl px-3 py-2">
                    <div className="text-[10px] text-[var(--text-secondary)]">Total Spend</div>
                    <div className="text-sm font-bold">{formatMoney(d.summary.total_spend, detailEnv?.currency)}</div>
                  </div>
                  <div className="rona-surface-alt rounded-xl px-3 py-2">
                    <div className="text-[10px] text-[var(--text-secondary)]">AOV</div>
                    <div className="text-sm font-bold">{formatMoney(d.summary.avg_order_value, detailEnv?.currency)}</div>
                  </div>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Preferred Categories</h3>
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {(d.preferred_categories || []).slice(0, 6).map((c: any) => (
                      <li key={c.category} className="flex justify-between rounded-lg bg-[var(--bg-secondary)] px-3 py-1.5">
                        <span>{c.category}</span>
                        <span className="font-mono-num font-semibold">{formatMoney(c.spend, detailEnv?.currency)}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Next Recommended Products</h3>
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {(d.recommended_next_products || []).map((r: any) => (
                      <li key={r.product_key} className="flex justify-between rounded-lg border border-[var(--border-hairline)] px-3 py-1.5">
                        <span className="truncate pr-2">{r.product_name}</span>
                        <span className="shrink-0 text-[11px] text-[var(--text-secondary)]">{r.category_name}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Chronological Order Timeline</h3>
                <div className="mt-2 max-h-56 overflow-auto rounded-xl border border-[var(--border-hairline)]">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                      <tr>
                        <th className="px-3 py-2">Order</th>
                        <th className="px-3 py-2">Date</th>
                        <th className="px-3 py-2">Status</th>
                        <th className="px-3 py-2">Items</th>
                        <th className="px-3 py-2">Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                      {(d.orders || []).map((o: any) => (
                        <tr key={o.order_id}>
                          <td className="px-3 py-1.5">{o.order_id}</td>
                          <td className="px-3 py-1.5">{String(o.ordered_at).slice(0, 10)}</td>
                          <td className="px-3 py-1.5">{o.order_status}</td>
                          <td className="px-3 py-1.5">{o.item_count}</td>
                          <td className="px-3 py-1.5">{formatMoney(o.net_merchandise_value, detailEnv?.currency)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
