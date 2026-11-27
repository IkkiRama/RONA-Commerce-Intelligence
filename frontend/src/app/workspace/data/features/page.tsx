"use client";

import React, { useEffect, useState } from "react";
import { useRona } from "@/components/RonaContext";
import { apiGet } from "@/lib/api";

export default function FeatureStorePage() {
  const { datasetId } = useRona();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/v1/data/feature-store?dataset_id=${encodeURIComponent(datasetId)}`).then(setData).catch(() => setData(null));
  }, [datasetId]);

  if (!data) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading point-in-time feature definitions...</div>;

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Point-in-Time Customer Feature Store</h1>
        <p className="text-xs text-[var(--text-secondary)]">
          Cutoff: <strong className="font-mono-num">{data.cutoff_date || "N/A"}</strong> · Entities: <strong className="font-mono-num">{data.total_entities}</strong> · Strictly excludes post-cutoff purchase leakage.
        </p>
      </div>

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <h2 className="text-sm font-bold">Feature Definitions</h2>
        <table className="mt-3 w-full text-left text-xs">
          <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">Feature</th>
              <th className="px-3 py-2">Grain</th>
              <th className="px-3 py-2">Window</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Definition</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {(data.definitions || []).map((f: any) => (
              <tr key={f.name}>
                <td className="font-mono-num px-3 py-2 font-bold">{f.name}</td>
                <td className="px-3 py-2">{f.grain}</td>
                <td className="font-mono-num px-3 py-2">{f.window}</td>
                <td className="font-mono-num px-3 py-2">{f.dtype}</td>
                <td className="px-3 py-2 text-[var(--text-secondary)]">{f.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {data.sample?.length > 0 && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <h2 className="text-sm font-bold">Point-in-Time Sample Entities</h2>
          <table className="mt-3 w-full text-left text-xs font-mono-num">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                {Object.keys(data.sample[0]).map((k) => <th key={k} className="px-3 py-2">{k}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {data.sample.map((r: any, i: number) => (
                <tr key={i}>
                  {Object.values(r).map((v: any, j: number) => <td key={j} className="px-3 py-1.5">{String(v)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
