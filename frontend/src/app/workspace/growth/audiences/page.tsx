"use client";

import React, { useEffect, useState } from "react";
import { Plus, ShieldCheck, Trash2 } from "lucide-react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiPost, formatMoney, ProvenanceEnvelope } from "@/lib/api";
import { exportRowsCsv } from "@/lib/export";

interface Rule {
  field: string;
  op: string;
  value: string;
}

export default function AudienceBuilderPage() {
  const { datasetId } = useRona();
  const [logic, setLogic] = useState<"AND" | "OR">("AND");
  const [rules, setRules] = useState<Rule[]>([
    { field: "frequency", op: ">=", value: "2" },
    { field: "recency_days", op: "<=", value: "90" },
  ]);
  const [saveName, setSaveName] = useState("");
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const evaluate = async (save = false) => {
    setErr(null);
    try {
      const res = await apiPost<ProvenanceEnvelope>("/api/v1/growth/audiences", {
        dataset_id: datasetId,
        logic,
        rules,
        save_name: save && saveName.trim() ? saveName.trim() : null,
      });
      setEnv(res);
      if (save) setSaveName("");
    } catch (e: any) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    evaluate(false);
  }, [datasetId]);

  const d = env?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Audience Builder & Responsible Targeting"
        subtitle="Compose behavioral RFM segments with AND/OR logic. Sensitive protected attributes are strictly blocked."
        moduleColor="var(--pastel-blush)"
      />

      <div className="rona-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs">
            <span className="font-bold">Combine Rules:</span>
            {(["AND", "OR"] as const).map((l) => (
              <button key={l} type="button" onClick={() => setLogic(l)} className={`rounded-lg border px-3 py-1 font-bold ${logic === l ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
                {l}
              </button>
            ))}
          </div>
          <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[var(--pastel-mint-ink)]">
            <ShieldCheck className="h-4 w-4" />
            <span>Authorized Behavioral Features Only</span>
          </div>
        </div>

        <div className="space-y-2">
          {rules.map((r, idx) => (
            <div key={idx} className="flex flex-wrap items-center gap-2 text-xs">
              <select
                value={r.field}
                onChange={(e) => setRules(rules.map((x, i) => (i === idx ? { ...x, field: e.target.value } : x)))}
                className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5"
              >
                <option value="recency_days">recency_days</option>
                <option value="frequency">frequency</option>
                <option value="monetary">monetary</option>
                <option value="avg_order_value">avg_order_value</option>
                <option value="country">country</option>
                <option value="state">state</option>
              </select>
              <select
                value={r.op}
                onChange={(e) => setRules(rules.map((x, i) => (i === idx ? { ...x, op: e.target.value } : x)))}
                className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5"
              >
                <option value=">=">&gt;=</option>
                <option value="<=">&lt;=</option>
                <option value=">">&gt;</option>
                <option value="<">&lt;</option>
                <option value="equals">equals</option>
              </select>
              <input
                value={r.value}
                onChange={(e) => setRules(rules.map((x, i) => (i === idx ? { ...x, value: e.target.value } : x)))}
                className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num"
              />
              <button type="button" onClick={() => setRules(rules.filter((_, i) => i !== idx))} className="rounded p-1.5 text-red-600 hover:bg-[var(--bg-secondary)]" aria-label="Delete rule">
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-2">
          <button type="button" onClick={() => setRules([...rules, { field: "monetary", op: ">=", value: "100" }])} className="inline-flex items-center gap-1 rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 text-xs font-semibold">
            <Plus className="h-3.5 w-3.5" /> Add Condition
          </button>
          <button type="button" onClick={() => evaluate(false)} className="rounded-xl bg-[#382A32] px-4 py-1.5 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Preview Segment
          </button>
          <input value={saveName} onChange={(e) => setSaveName(e.target.value)} placeholder="Segment name to save..." className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs" />
          <button type="button" onClick={() => evaluate(true)} className="rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
            Save Segment
          </button>
        </div>
        {err && <div className="text-xs text-red-600">{err}</div>}
      </div>

      {d && (
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="rona-card rounded-2xl p-4">
            <div className="text-xs text-[var(--text-secondary)]">Matched Buyers</div>
            <div className="font-mono-num mt-1 text-2xl font-bold">{d.matched_count}</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="text-xs text-[var(--text-secondary)]">Share of Eligible Base</div>
            <div className="font-mono-num mt-1 text-2xl font-bold">{d.share_pct}%</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="text-xs text-[var(--text-secondary)]">Avg Segment Spend</div>
            <div className="font-mono-num mt-1 text-2xl font-bold">{formatMoney(d.avg_monetary, env?.currency)}</div>
          </div>
          <div className="rona-card rounded-2xl p-4">
            <div className="text-xs text-[var(--text-secondary)]">Avg Orders</div>
            <div className="font-mono-num mt-1 text-2xl font-bold">{d.avg_frequency}</div>
          </div>
        </div>
      )}

      {d?.preview?.length > 0 && (
        <div className="rona-card rounded-2xl p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold">Pseudonymous Segment Preview (Top 20 by Spend)</h3>
            <button type="button" onClick={() => exportRowsCsv(d.preview, `${datasetId}_audience_preview.csv`)} className="rounded-xl border border-[var(--border-hairline)] px-3 py-1 text-xs font-semibold">
              Export CSV
            </button>
          </div>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2">Pseudo ID</th>
                  <th className="px-3 py-2">Region</th>
                  <th className="px-3 py-2">Recency (d)</th>
                  <th className="px-3 py-2">Frequency</th>
                  <th className="px-3 py-2">Monetary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
                {d.preview.map((p: any) => (
                  <tr key={p.pseudo_id}>
                    <td className="px-3 py-2">{p.pseudo_id}</td>
                    <td className="px-3 py-2 font-sans">{p.state}, {p.country}</td>
                    <td className="px-3 py-2">{p.recency_days}</td>
                    <td className="px-3 py-2">{p.frequency}</td>
                    <td className="px-3 py-2">{formatMoney(p.monetary, env?.currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
