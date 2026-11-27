"use client";

import React, { useEffect, useMemo, useState } from "react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, formatNum, ProvenanceEnvelope } from "@/lib/api";
import { exportRowsCsv } from "@/lib/export";

export default function ProductsPage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [search, setSearch] = useState("");
  const [abcFilter, setAbcFilter] = useState("ALL");

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/bi/products?dataset_id=${encodeURIComponent(datasetId)}&limit=150`).then(setEnv).catch(() => setEnv(null));
  }, [datasetId]);

  const products = useMemo(() => {
    const list = env?.data?.products || [];
    return list.filter((p: any) => {
      const matchText = !search || `${p.product_name} ${p.sku_code} ${p.category_name}`.toLowerCase().includes(search.toLowerCase());
      const matchAbc = abcFilter === "ALL" || p.abc_class === abcFilter;
      return matchText && matchAbc;
    });
  }, [env, search, abcFilter]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading ABC × XYZ product matrix...</div>;

  const matrix = env.data.matrix_counts || {};
  const cells = ["AX", "AY", "AZ", "BX", "BY", "BZ", "CX", "CY", "CZ"];

  return (
    <div className="space-y-6">
      <ProvenanceBanner envelope={env} title="Product Performance & ABC × XYZ Matrix" subtitle="SKU revenue importance (ABC) paired with demand volatility (XYZ) and lifecycle stage." moduleColor="var(--pastel-mint)" />

      {/* 3x3 ABC-XYZ Matrix */}
      <div className="rona-card rounded-2xl p-5">
        <h2 className="text-sm font-bold">ABC × XYZ Inventory &amp; Demand Matrix (SKU Count)</h2>
        <div className="mt-3 grid grid-cols-3 gap-2 sm:grid-cols-9">
          {cells.map((c) => (
            <div key={c} className="rona-surface-alt rounded-xl p-3 text-center">
              <div className="text-xs font-bold text-[var(--text-secondary)]">{c}</div>
              <div className="font-mono-num mt-1 text-lg font-bold">{matrix[c] ?? 0}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Catalog Table */}
      <div className="rona-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter SKU, product, or category..."
              className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs"
            />
            {["ALL", "A", "B", "C"].map((cls) => (
              <button
                key={cls}
                type="button"
                onClick={() => setAbcFilter(cls)}
                className={`rounded-lg border px-2.5 py-1 text-xs font-semibold ${abcFilter === cls ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}
              >
                {cls === "ALL" ? "All Classes" : `Class ${cls}`}
              </button>
            ))}
          </div>
          <button type="button" onClick={() => exportRowsCsv(products, `${datasetId}_products.csv`)} className="rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
            Export CSV
          </button>
        </div>

        <div className="max-h-[460px] overflow-auto rounded-xl border border-[var(--border-hairline)]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Product</th>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2">Orders</th>
                <th className="px-3 py-2">Units</th>
                <th className="px-3 py-2">Value</th>
                <th className="px-3 py-2">ABC/XYZ</th>
                <th className="px-3 py-2">Lifecycle</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {products.map((p: any) => (
                <tr key={p.product_key} className="hover:bg-[var(--bg-secondary)]/50">
                  <td className="px-3 py-2 font-medium">{p.product_name}</td>
                  <td className="px-3 py-2 text-[var(--text-secondary)]">{p.category_name}</td>
                  <td className="font-mono-num px-3 py-2">{formatNum(p.order_count)}</td>
                  <td className="font-mono-num px-3 py-2">{formatNum(p.units_sold)}</td>
                  <td className="font-mono-num px-3 py-2">{formatMoney(p.merchandise_value, env.currency)}</td>
                  <td className="font-mono-num px-3 py-2 font-bold">{p.abc_xyz}</td>
                  <td className="px-3 py-2">{p.lifecycle}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
