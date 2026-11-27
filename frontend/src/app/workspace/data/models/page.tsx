"use client";

import React, { useEffect, useState } from "react";
import { useRona } from "@/components/RonaContext";
import { apiGet, apiPost } from "@/lib/api";

export default function ModelLabRegistryPage() {
  const { datasetId, adminToken } = useRona();
  const [registry, setRegistry] = useState<any[]>([]);
  const [drift, setDrift] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    apiGet(`/api/v1/mlops/registry?dataset_id=${encodeURIComponent(datasetId)}`).then((r) => setRegistry(r.models || [])).catch(() => setRegistry([]));
    apiGet(`/api/v1/mlops/drift?dataset_id=${encodeURIComponent(datasetId)}`).then(setDrift).catch(() => setDrift(null));
  };

  useEffect(() => {
    load();
  }, [datasetId]);

  const promote = async (id: string) => {
    setMsg(null);
    try {
      await apiPost(`/api/v1/mlops/registry/${id}/promote`, {}, { "X-RONA-Admin-Token": adminToken });
      setMsg(`Promoted ${id} to Champion.`);
      load();
    } catch (e: any) {
      setMsg(`Admin required: ${e.message} (Set token in System → Settings).`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Model Lab, Registry &amp; Drift Monitor</h1>
        <p className="text-xs text-[var(--text-secondary)]">Versioned model runs, PSI / Kolmogorov-Smirnov distribution drift checks, and champion-challenger promotion.</p>
        {msg && <div className="mt-2 text-xs font-semibold text-[#C4481B]">{msg}</div>}
      </div>

      {drift?.supported && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <h2 className="text-sm font-bold">Feature Distribution Drift (Early Cohort n={drift.ref_n} vs Recent Cohort n={drift.cur_n})</h2>
          <table className="mt-3 w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Feature</th>
                <th className="px-3 py-2">Ref Mean</th>
                <th className="px-3 py-2">Current Mean</th>
                <th className="px-3 py-2">PSI</th>
                <th className="px-3 py-2">KS Stat</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {drift.features.map((f: any) => (
                <tr key={f.feature}>
                  <td className="px-3 py-2 font-semibold">{f.feature}</td>
                  <td className="px-3 py-2">{f.ref_mean}</td>
                  <td className="px-3 py-2">{f.cur_mean}</td>
                  <td className="px-3 py-2">{f.psi}</td>
                  <td className="px-3 py-2">{f.ks_stat}</td>
                  <td className="px-3 py-2 font-sans font-semibold">{f.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <h2 className="text-sm font-bold">Model Registry ({registry.length} versions)</h2>
        {registry.length === 0 ? (
          <p className="mt-2 text-xs text-[var(--text-secondary)]">Run Churn Prediction or CLV Modeling to log versioned models for this dataset.</p>
        ) : (
          <table className="mt-3 w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Model ID</th>
                <th className="px-3 py-2">Task</th>
                <th className="px-3 py-2">Algorithm</th>
                <th className="px-3 py-2">Version</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Metrics</th>
                <th className="px-3 py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {registry.map((m) => (
                <tr key={m.model_id}>
                  <td className="px-3 py-2">{m.model_id}</td>
                  <td className="px-3 py-2 font-sans">{m.task_type}</td>
                  <td className="px-3 py-2">{m.algorithm}</td>
                  <td className="px-3 py-2">{m.version}</td>
                  <td className="px-3 py-2 font-sans font-bold">{m.is_champion ? "Champion" : "Candidate"}</td>
                  <td className="px-3 py-2 text-[11px]">{JSON.stringify(m.metrics)}</td>
                  <td className="px-3 py-2">
                    <button type="button" onClick={() => promote(m.model_id)} className="rounded-lg border border-[var(--border-hairline)] px-2.5 py-1 font-sans text-xs font-semibold hover:bg-[var(--bg-secondary)]">
                      Promote
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
