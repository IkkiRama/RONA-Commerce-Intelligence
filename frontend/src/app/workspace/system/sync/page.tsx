"use client";

import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { apiGet, apiPost } from "@/lib/api";

export default function DataSyncPage() {
  const { adminToken, refreshDatasets } = useRona();
  const [status, setStatus] = useState<any>(null);
  const [scope, setScope] = useState("synthetic_commerce");
  const [running, setRunning] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    apiGet("/api/v1/sync/status").then(setStatus).catch(() => setStatus(null));
  };

  useEffect(() => {
    load();
  }, []);

  const triggerSync = async () => {
    setRunning(true);
    setMsg(null);
    try {
      const res = await apiPost("/api/v1/sync/run", { dataset_scope: scope, force_download: false }, { "X-RONA-Admin-Token": adminToken });
      setMsg(`Sync ${res.job_id} completed.`);
      await refreshDatasets();
      load();
    } catch (e: any) {
      setMsg(`Sync blocked: ${e.message} (Set Admin Token in System → Settings).`);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
        <div>
          <h1 className="font-editorial text-2xl font-bold">11-Step Data Sync Center</h1>
          <p className="text-xs text-[var(--text-secondary)]">Checksum-cached retrieval, relational validation, DuckDB backup snapshot &amp; rollback protection.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select value={scope} onChange={(e) => setScope(e.target.value)} className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-semibold">
            <option value="synthetic_commerce">Synthetic Commerce Studio</option>
            <option value="uci_retail_ii">UCI Online Retail II</option>
            <option value="olist_brazil">Olist Brazil</option>
            <option value="all">Update All Sources</option>
          </select>
          <button type="button" onClick={triggerSync} disabled={running} className="inline-flex items-center gap-1.5 rounded-xl bg-[#C4481B] px-4 py-2 font-bold text-white">
            <RefreshCw className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`} />
            <span>{running ? "Synchronizing..." : "Run Sync Pipeline"}</span>
          </button>
        </div>
      </div>

      {msg && <div className="rona-surface-alt rounded-xl p-3 text-xs font-semibold">{msg}</div>}

      {status?.latest_steps?.length > 0 && (
        <div className="rona-card rounded-2xl p-5">
          <h2 className="text-sm font-bold">Latest Job Steps ({status.jobs?.[0]?.job_id})</h2>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {status.latest_steps.map((s: any) => (
              <div key={s.step_number} className="rona-surface-alt rounded-xl p-3">
                <div className="flex justify-between font-mono-num">
                  <span className="font-bold">Step {s.step_number}/11</span>
                  <span className="uppercase">{s.status}</span>
                </div>
                <div className="mt-1 font-semibold">{s.step_name}</div>
                {s.detail && <div className="mt-1 truncate text-[11px] text-[var(--text-secondary)]">{s.detail}</div>}
              </div>
            ))}
          </div>
        </div>
      )}

      {status?.jobs?.length > 0 && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <h2 className="text-sm font-bold">Recent Sync History</h2>
          <table className="mt-3 w-full text-left text-xs font-mono-num">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Job ID</th>
                <th className="px-3 py-2">Scope</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Steps</th>
                <th className="px-3 py-2">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {status.jobs.map((j: any) => (
                <tr key={j.job_id}>
                  <td className="px-3 py-2">{j.job_id}</td>
                  <td className="px-3 py-2">{j.dataset_scope}</td>
                  <td className="px-3 py-2 font-bold">{j.status}</td>
                  <td className="px-3 py-2">{j.current_step}/{j.total_steps}</td>
                  <td className="px-3 py-2">{j.started_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
