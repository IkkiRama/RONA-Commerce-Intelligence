"use client";

import React, { useState } from "react";
import { Upload } from "lucide-react";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { API_BASE } from "@/lib/api";

export default function DataExplorerPage() {
  const { datasets, setDatasetId, refreshDatasets } = useRona();
  const [file, setFile] = useState<File | null>(null);
  const [dsName, setDsName] = useState("My Commerce CSV");
  const [currency, setCurrency] = useState("USD");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setMsg(null);
    setErr(null);
    const fd = new FormData();
    fd.append("file", file);
    fd.append("dataset_name", dsName);
    fd.append("currency", currency);
    try {
      const res = await fetch(`${API_BASE}/api/v1/data/upload`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setMsg(`Ingested ${data.orders} orders into ${data.dataset_id}.`);
      await refreshDatasets();
      setDatasetId(data.dataset_id);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Data Explorer &amp; Authorized File Ingestion</h1>
        <p className="text-xs text-[var(--text-secondary)]">
          Inspect dataset coverage, capability flags, licenses, or upload an authorized CSV/XLSX order ledger (25 MB cap, temporary staging cleaned immediately).
        </p>
      </div>

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <h2 className="text-sm font-bold">Warehouse Dataset Registry</h2>
        <table className="mt-3 w-full text-left text-xs">
          <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">Dataset</th>
              <th className="px-3 py-2">Provenance</th>
              <th className="px-3 py-2">License</th>
              <th className="px-3 py-2">Window</th>
              <th className="px-3 py-2">Currency</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {datasets.map((d) => (
              <tr key={d.dataset_id}>
                <td className="px-3 py-2 font-semibold">{d.name}</td>
                <td className="px-3 py-2"><ProvenanceBadge mode={d.provenance_mode} /></td>
                <td className="px-3 py-2">{d.license}</td>
                <td className="font-mono-num px-3 py-2">{d.min_date ? `${d.min_date} → ${d.max_date}` : "—"}</td>
                <td className="font-mono-num px-3 py-2">{d.currency || "—"}</td>
                <td className="px-3 py-2">{d.status}</td>
                <td className="px-3 py-2">
                  {d.status === "ready" && (
                    <button type="button" onClick={() => setDatasetId(d.dataset_id)} className="rounded-lg border border-[var(--border-hairline)] px-2.5 py-1 font-semibold hover:bg-[var(--bg-secondary)]">
                      Activate
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <form onSubmit={handleUpload} className="rona-card rounded-2xl p-5 space-y-3 text-xs">
        <h2 className="text-sm font-bold flex items-center gap-2">
          <Upload className="h-4 w-4 text-[#F47748]" />
          <span>Upload Authorized Commerce CSV / XLSX</span>
        </h2>
        <p className="text-[var(--text-secondary)]">Expected columns (aliases auto-mapped): order_id, ordered_at, product_key/sku, quantity, unit_price, optional customer_id &amp; category.</p>
        <div className="grid gap-3 sm:grid-cols-4 items-end">
          <input type="file" accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] || null)} className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] p-2" />
          <input value={dsName} onChange={(e) => setDsName(e.target.value)} placeholder="Dataset name" className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2" />
          <input value={currency} onChange={(e) => setCurrency(e.target.value)} placeholder="Currency (USD/IDR)" className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2 font-mono-num" />
          <button type="submit" className="rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">Ingest File</button>
        </div>
        {msg && <div className="font-semibold text-[var(--pastel-mint-ink)]">{msg}</div>}
        {err && <div className="font-semibold text-red-600">{err}</div>}
      </form>
    </div>
  );
}
