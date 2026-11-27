"use client";

import React, { useEffect, useState } from "react";
import { useRona } from "@/components/RonaContext";
import { apiGet, apiPost } from "@/lib/api";

export default function ApiManagementPage() {
  const { adminToken } = useRona();
  const [connectors, setConnectors] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    apiGet("/api/v1/connectors").then((r) => setConnectors(r.connectors || [])).catch(() => setConnectors([]));
  };

  useEffect(() => {
    load();
  }, []);

  const testConn = async (id: string) => {
    setMsg(null);
    try {
      const res = await apiPost(`/api/v1/connectors/${id}/test`, {}, { "X-RONA-Admin-Token": adminToken });
      setMsg(`${id}: ${res.status} (${res.detail}${res.latency_ms !== null ? `, ${res.latency_ms}ms` : ""})`);
      load();
    } catch (e: any) {
      setMsg(`Admin token required: ${e.message}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">API Management &amp; Connector Health</h1>
        <p className="text-xs text-[var(--text-secondary)]">Credentials stay strictly server-side (.env). Includes latency tracking, circuit-breaker counts, and BigQuery scan-byte caps.</p>
        {msg && <div className="mt-2 text-xs font-semibold text-[#C4481B]">{msg}</div>}
      </div>

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">Connector</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Auth</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Latency</th>
              <th className="px-3 py-2">Notes</th>
              <th className="px-3 py-2">Test</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)]">
            {connectors.map((c) => (
              <tr key={c.connector_id}>
                <td className="px-3 py-2 font-semibold">{c.name}</td>
                <td className="font-mono-num px-3 py-2">{c.connector_type}</td>
                <td className="px-3 py-2">{c.auth_configured ? "Configured" : "Not Set"}</td>
                <td className="font-mono-num px-3 py-2 font-bold">{c.status}{c.circuit_open ? " (OPEN)" : ""}</td>
                <td className="font-mono-num px-3 py-2">{c.last_latency_ms !== null ? `${c.last_latency_ms} ms` : "—"}</td>
                <td className="px-3 py-2 text-[var(--text-secondary)]">{c.notes}</td>
                <td className="px-3 py-2">
                  <button type="button" onClick={() => testConn(c.connector_id)} className="rounded-lg border border-[var(--border-hairline)] px-2.5 py-1 font-semibold hover:bg-[var(--bg-secondary)]">
                    Test
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
