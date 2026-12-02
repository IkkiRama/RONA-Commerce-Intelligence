"use client";

import React, { useEffect, useState } from "react";
import { Archive, CalendarClock, RefreshCw, RotateCcw, Webhook } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { apiGet, apiPost } from "@/lib/api";

export default function DataSyncPage() {
  const { adminToken, refreshDatasets } = useRona();
  const [status, setStatus] = useState<any>(null);
  const [backups, setBackups] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [webhookEvents, setWebhookEvents] = useState<any[]>([]);
  const [scope, setScope] = useState("synthetic_commerce");
  const [backupLabel, setBackupLabel] = useState("manual");
  const [running, setRunning] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    apiGet("/api/v1/sync/status").then(setStatus).catch(() => setStatus(null));
    apiGet("/api/v1/admin/backups").then((r) => setBackups(r.backups || [])).catch(() => setBackups([]));
    apiGet("/api/v1/admin/schedules").then((r) => setSchedules(r.schedules || [])).catch(() => setSchedules([]));
    apiGet("/api/v1/webhooks/events").then((r) => setWebhookEvents(r.events || [])).catch(() => setWebhookEvents([]));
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

  const createSnapshot = async () => {
    setBusyAction("create_backup");
    setMsg(null);
    try {
      const res = await apiPost("/api/v1/admin/backups/create", { label: backupLabel || "manual" }, { "X-RONA-Admin-Token": adminToken });
      setMsg(`Snapshot created: ${res.filename} (${res.size_mb} MB).`);
      load();
    } catch (e: any) {
      setMsg(`Snapshot blocked: ${e.message} (Set Admin Token in System → Settings).`);
    } finally {
      setBusyAction(null);
    }
  };

  const restoreSnapshot = async (filename: string) => {
    setBusyAction(filename);
    setMsg(null);
    try {
      const res = await apiPost("/api/v1/admin/backups/restore", { filename }, { "X-RONA-Admin-Token": adminToken });
      setMsg(`Restored ${res.restored} (${res.datasets_verified} datasets verified). Safety snapshot: ${res.safety_snapshot || "none"}.`);
      await refreshDatasets();
      load();
    } catch (e: any) {
      setMsg(`Restore blocked: ${e.message}`);
    } finally {
      setBusyAction(null);
    }
  };

  const updateSchedule = async (sched: any, intervalHours: number, enabled: boolean) => {
    setBusyAction(sched.schedule_id);
    setMsg(null);
    try {
      await apiPost(
        "/api/v1/admin/schedules",
        {
          schedule_id: sched.schedule_id,
          name: sched.name,
          dataset_scope: sched.dataset_scope,
          interval_hours: intervalHours,
          enabled,
        },
        { "X-RONA-Admin-Token": adminToken },
      );
      setMsg(`Updated schedule ${sched.schedule_id} (${intervalHours}h, ${enabled ? "enabled" : "paused"}).`);
      load();
    } catch (e: any) {
      setMsg(`Schedule update blocked: ${e.message} (Set Admin Token in System → Settings).`);
    } finally {
      setBusyAction(null);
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

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Warehouse Snapshot Backups & Rollback */}
        <div className="rona-card rounded-2xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Archive className="h-4 w-4 text-[#C4481B]" />
              <h2 className="text-sm font-bold">Warehouse Snapshot Backups &amp; Rollback</h2>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <input
                type="text"
                value={backupLabel}
                onChange={(e) => setBackupLabel(e.target.value)}
                aria-label="Snapshot label"
                placeholder="label"
                className="w-24 rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-2 py-1 font-mono-num"
              />
              <button
                type="button"
                onClick={createSnapshot}
                disabled={busyAction === "create_backup"}
                className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-bold hover:opacity-90"
              >
                {busyAction === "create_backup" ? "Snapshotting..." : "Create Snapshot"}
              </button>
            </div>
          </div>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">Immutable `.duckdb.bak` snapshots with DuckDB integrity check before rollback.</p>
          {backups.length === 0 ? (
            <p className="mt-3 text-xs text-[var(--text-secondary)]">No snapshots stored yet. Create a snapshot or run the 11-step sync pipeline.</p>
          ) : (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-xs font-mono-num">
                <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                  <tr>
                    <th className="px-2.5 py-2">Snapshot</th>
                    <th className="px-2.5 py-2">Size</th>
                    <th className="px-2.5 py-2">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-hairline)]">
                  {backups.slice(0, 8).map((b) => (
                    <tr key={b.filename}>
                      <td className="px-2.5 py-2 truncate max-w-[200px]" title={b.filename}>{b.filename}</td>
                      <td className="px-2.5 py-2">{b.size_mb} MB</td>
                      <td className="px-2.5 py-2">
                        <button
                          type="button"
                          onClick={() => restoreSnapshot(b.filename)}
                          disabled={busyAction === b.filename}
                          className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2 py-1 font-sans text-xs font-semibold hover:bg-[var(--bg-secondary)]"
                        >
                          <RotateCcw className="h-3 w-3" />
                          <span>{busyAction === b.filename ? "Restoring..." : "Restore"}</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Persistent Sync Schedules */}
        <div className="rona-card rounded-2xl p-5">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-[#2A6F97]" />
            <h2 className="text-sm font-bold">Persistent Sync Schedules</h2>
          </div>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">DuckDB-persisted automation cadences for incremental refresh and integrity verification.</p>
          <div className="mt-3 space-y-2.5 text-xs">
            {schedules.map((sc) => (
              <div key={sc.schedule_id} className="rona-surface-alt flex flex-wrap items-center justify-between gap-2 rounded-xl p-3">
                <div>
                  <div className="font-bold">{sc.name}</div>
                  <div className="font-mono-num text-[11px] text-[var(--text-secondary)]">
                    scope={sc.dataset_scope} · next={sc.next_run_at ? sc.next_run_at.slice(0, 16) : "paused"}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={sc.interval_hours}
                    aria-label={`Interval for ${sc.schedule_id}`}
                    onChange={(e) => updateSchedule(sc, Number(e.target.value), Boolean(sc.enabled))}
                    className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2 py-1 font-mono-num font-semibold"
                  >
                    <option value={6}>6h</option>
                    <option value={12}>12h</option>
                    <option value={24}>24h</option>
                    <option value={48}>48h</option>
                  </select>
                  <button
                    type="button"
                    disabled={busyAction === sc.schedule_id}
                    onClick={() => updateSchedule(sc, Number(sc.interval_hours), !sc.enabled)}
                    className={`rounded-lg px-2.5 py-1 font-bold ${sc.enabled ? "bg-[#B8EBD1] text-[#173E2B]" : "border border-[var(--border-hairline)] bg-[var(--bg-surface)]"}`}
                  >
                    {sc.enabled ? "Enabled" : "Paused"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Verified Commerce Webhooks */}
      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <div className="flex items-center gap-2">
          <Webhook className="h-4 w-4 text-[#B62B66]" />
          <h2 className="text-sm font-bold">Verified Commerce Webhooks (HMAC-SHA256)</h2>
        </div>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Receives signed payloads on <code className="font-mono-num">POST /api/v1/webhooks/commerce</code>, verifies <code className="font-mono-num">X-RONA-Signature</code>, scrubs PII, and deduplicates by <code className="font-mono-num">event_id</code>.
        </p>
        {webhookEvents.length === 0 ? (
          <div className="rona-surface-alt mt-3 rounded-xl p-3 text-xs text-[var(--text-secondary)]">
            No webhook deliveries logged yet. Send a signed JSON event with header <code className="font-mono-num">X-RONA-Signature</code> to record verified order/customer webhook receipts.
          </div>
        ) : (
          <table className="mt-3 w-full text-left text-xs font-mono-num">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Event ID</th>
                <th className="px-3 py-2">Source</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Received</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)]">
              {webhookEvents.map((ev) => (
                <tr key={ev.event_id}>
                  <td className="px-3 py-2">{ev.event_id}</td>
                  <td className="px-3 py-2 font-sans">{ev.source}</td>
                  <td className="px-3 py-2">{ev.event_type}</td>
                  <td className="px-3 py-2 font-sans font-bold">{ev.status}</td>
                  <td className="px-3 py-2">{ev.received_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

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
