"use client";

import React, { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, Plus, Trash2 } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

interface WidgetConfig {
  id: string;
  title: string;
  metricKey: string;
}

const DEFAULT_WIDGETS: WidgetConfig[] = [
  { id: "w1", title: "Gross Merchandise Value", metricKey: "gmv" },
  { id: "w2", title: "Average Order Value", metricKey: "aov" },
  { id: "w3", title: "Repeat Purchase Rate (%)", metricKey: "repeat_purchase_rate_pct" },
  { id: "w4", title: "90-Day Inactivity Rate (%)", metricKey: "inactive_90d_rate_pct" },
];

export default function CustomDashboardPage() {
  const { datasetId } = useRona();
  const [widgets, setWidgets] = useState<WidgetConfig[]>(DEFAULT_WIDGETS);
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [newMetric, setNewMetric] = useState("valid_orders");

  useEffect(() => {
    const saved = localStorage.getItem("rona_custom_widgets");
    if (saved) {
      try {
        setWidgets(JSON.parse(saved));
      } catch {
        /* ignore */
      }
    }
  }, []);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/bi/overview?dataset_id=${encodeURIComponent(datasetId)}`).then(setEnv).catch(() => setEnv(null));
  }, [datasetId]);

  const updateWidgets = (next: WidgetConfig[]) => {
    setWidgets(next);
    localStorage.setItem("rona_custom_widgets", JSON.stringify(next));
  };

  const move = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= widgets.length) return;
    const copy = [...widgets];
    [copy[idx], copy[target]] = [copy[target], copy[idx]];
    updateWidgets(copy);
  };

  const addWidget = () => {
    const id = `w-${Date.now()}`;
    updateWidgets([...widgets, { id, title: newMetric.replace(/_/g, " ").toUpperCase(), metricKey: newMetric }]);
  };

  const kpis = env?.data?.kpis || {};

  return (
    <div className="space-y-6">
      <div className="rona-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
        <div>
          <h1 className="font-editorial text-2xl font-bold">Custom Reorderable Dashboard</h1>
          <p className="text-xs text-[var(--text-secondary)]">Autosaved locally; values reflect the active dataset ({env?.dataset_name || datasetId}).</p>
        </div>
        <div className="flex items-center gap-2">
          <select value={newMetric} onChange={(e) => setNewMetric(e.target.value)} className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-semibold">
            <option value="valid_orders">Valid Orders</option>
            <option value="net_merchandise_value">Net Merchandise Value</option>
            <option value="cancellation_rate_pct">Cancellation Rate %</option>
            <option value="active_identified_customers">Active Identified Buyers</option>
            <option value="avg_review_score">Average Review Score</option>
          </select>
          <button type="button" onClick={addWidget} className="inline-flex items-center gap-1 rounded-xl bg-[#C4481B] px-3 py-1.5 text-xs font-bold text-white">
            <Plus className="h-3.5 w-3.5" /> Add Widget
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {widgets.map((w, idx) => {
          const val = kpis[w.metricKey];
          const isMoney = ["gmv", "aov", "net_merchandise_value"].includes(w.metricKey);
          return (
            <div key={w.id} className="rona-card rounded-2xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[var(--text-secondary)]">{w.title}</span>
                <div className="flex items-center gap-1">
                  <button type="button" onClick={() => move(idx, -1)} className="rounded p-1 hover:bg-[var(--bg-secondary)]" aria-label="Move up"><ArrowUp className="h-3.5 w-3.5" /></button>
                  <button type="button" onClick={() => move(idx, 1)} className="rounded p-1 hover:bg-[var(--bg-secondary)]" aria-label="Move down"><ArrowDown className="h-3.5 w-3.5" /></button>
                  <button type="button" onClick={() => updateWidgets(widgets.filter((x) => x.id !== w.id))} className="rounded p-1 text-red-600 hover:bg-[var(--bg-secondary)]" aria-label="Remove widget"><Trash2 className="h-3.5 w-3.5" /></button>
                </div>
              </div>
              <div className="font-mono-num text-3xl font-bold">
                {val === null || val === undefined ? "—" : isMoney ? formatMoney(Number(val), env?.currency) : String(val)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
