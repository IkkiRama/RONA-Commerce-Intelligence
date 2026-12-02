"use client";

import React, { useState } from "react";
import { Download, Upload } from "lucide-react";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { API_BASE, DatasetInfo } from "@/lib/api";
import { downloadBlob } from "@/lib/export";

const SAMPLE_CSV_TEMPLATE = [
  "order_id,ordered_at,product_key,product_name,category,quantity,unit_price,customer_id",
  "ORD-1001,2026-09-02,SKU-TEA-01,Ceramic Matcha Bowl,Tableware,1,28.50,CUST-A01",
  "ORD-1001,2026-09-02,SKU-LIN-02,Woven Linen Napkin Set,Dining,2,14.00,CUST-A01",
  "ORD-1002,2026-09-05,SKU-JAR-04,Amber Apothecary Jar,Home Decor,1,22.00,CUST-B02",
  "ORD-1003,2026-09-11,SKU-TEA-01,Ceramic Matcha Bowl,Tableware,2,28.50,CUST-A01",
  "ORD-1004,2026-09-18,SKU-MUG-08,Speckled Stoneware Mug,Tableware,3,16.50,CUST-C03",
  "ORD-1005,2026-10-03,SKU-LIN-02,Woven Linen Napkin Set,Dining,1,14.00,CUST-B02",
].join("\n");

function getCapabilityTags(d: DatasetInfo): string[] {
  const tags: string[] = [];
  if (d.supports_events) tags.push("Events");
  if (d.supports_uplift) tags.push("Uplift");
  if (d.supports_reviews) tags.push("Reviews");
  if (d.supports_delivery) tags.push("Delivery");
  if (d.supports_inventory) tags.push("Inventory");
  if (d.supports_margins) tags.push("Margins");
  return tags;
}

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
              <th className="px-3 py-2">Capabilities</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {datasets.map((d) => {
              const caps = getCapabilityTags(d);
              return (
                <tr key={d.dataset_id}>
                  <td className="px-3 py-2 font-semibold">{d.name}</td>
                  <td className="px-3 py-2"><ProvenanceBadge mode={d.provenance_mode} /></td>
                  <td className="px-3 py-2">{d.license}</td>
                  <td className="font-mono-num px-3 py-2 whitespace-nowrap">{d.min_date ? `${d.min_date} → ${d.max_date}` : "—"}</td>
                  <td className="font-mono-num px-3 py-2">{d.currency || "—"}</td>
                  <td className="px-3 py-2">
                    <div className="flex flex-wrap gap-1">
                      {caps.length > 0 ? (
                        caps.map((c) => (
                          <span key={c} className="rounded-md bg-[var(--bg-secondary)] px-1.5 py-0.5 text-[10px] font-semibold">
                            {c}
                          </span>
                        ))
                      ) : (
                        <span className="text-[11px] text-[var(--text-secondary)]">Orders</span>
                      )}
                    </div>
                  </td>
                  <td className="px-3 py-2">{d.status}</td>
                  <td className="px-3 py-2">
                    {d.status === "ready" && (
                      <button type="button" onClick={() => setDatasetId(d.dataset_id)} className="rounded-lg border border-[var(--border-hairline)] px-2.5 py-1 font-semibold hover:bg-[var(--bg-secondary)]">
                        Activate
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <form onSubmit={handleUpload} className="rona-card rounded-2xl p-5 space-y-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold flex items-center gap-2">
            <Upload className="h-4 w-4 text-[#F47748]" />
            <span>Upload Authorized Commerce CSV / XLSX</span>
          </h2>
          <button
            type="button"
            onClick={() => downloadBlob(SAMPLE_CSV_TEMPLATE, "rona_sample_orders_template.csv", "text/csv;charset=utf-8;")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-semibold hover:opacity-90"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Download Sample CSV Template</span>
          </button>
        </div>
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
