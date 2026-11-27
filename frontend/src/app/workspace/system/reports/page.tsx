"use client";

import React, { useEffect, useState } from "react";
import { Printer } from "lucide-react";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { API_BASE, apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";
import { downloadBlob, exportJson, exportRowsCsv, rowsToLatexTable } from "@/lib/export";

export default function ReportsPage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/bi/overview?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Assembling executive briefing report...</div>;

  const k = env.data.kpis;
  const trend = env.data.monthly_trend || [];
  const mdReport = [
    `# RONA Executive Briefing — ${env.dataset_name}`,
    `- Provenance: ${env.provenance_mode.toUpperCase()}`,
    `- Coverage: ${env.date_range.min_date} to ${env.date_range.max_date}`,
    `- GMV: ${formatMoney(k.gmv, env.currency)}`,
    `- Net Merchandise Value: ${formatMoney(k.net_merchandise_value, env.currency)}`,
    `- Repeat Purchase Rate: ${k.repeat_purchase_rate_pct}%`,
    "",
    "## Statistical Highlights",
    ...(env.data.briefing || []).map((b: string) => `- ${b}`),
  ].join("\n");

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Executive Briefing & Export Center"
        subtitle="Printable A4 analytical report and reproducible CSV, JSON, Markdown, and LaTeX exports."
        moduleColor="var(--bg-secondary)"
      />

      <div className="no-print flex flex-wrap gap-2 text-xs">
        <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1.5 rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
          <Printer className="h-3.5 w-3.5" /> Print / Save PDF
        </button>
        <button type="button" onClick={() => downloadBlob(mdReport, `${datasetId}_briefing.md`, "text/markdown")} className="rounded-xl border border-[var(--border-hairline)] px-3 py-2 font-semibold">Markdown</button>
        <button type="button" onClick={() => exportRowsCsv(trend, `${datasetId}_monthly_summary.csv`)} className="rounded-xl border border-[var(--border-hairline)] px-3 py-2 font-semibold">Trend CSV</button>
        <a href={`${API_BASE}/api/v1/data/export/xlsx?dataset_id=${encodeURIComponent(datasetId)}`} className="rounded-xl border border-[var(--border-hairline)] px-3 py-2 font-semibold">XLSX Workbook</a>
        <button type="button" onClick={() => exportJson(env, `${datasetId}_report.json`)} className="rounded-xl border border-[var(--border-hairline)] px-3 py-2 font-semibold">JSON</button>
        <button type="button" onClick={() => downloadBlob(rowsToLatexTable(trend, `${env.dataset_name} Monthly Summary`), `${datasetId}_summary.tex`, "text/plain")} className="rounded-xl border border-[var(--border-hairline)] px-3 py-2 font-semibold">LaTeX Table</button>
      </div>

      <div className="rona-card rounded-2xl p-6 space-y-4">
        <h2 className="font-editorial text-xl font-bold">Executive Briefing: {env.dataset_name}</h2>
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 font-mono-num text-xs">
          <div className="rona-surface-alt rounded-xl p-3">
            <div className="font-sans text-[var(--text-secondary)]">GMV</div>
            <div className="text-lg font-bold">{formatMoney(k.gmv, env.currency)}</div>
          </div>
          <div className="rona-surface-alt rounded-xl p-3">
            <div className="font-sans text-[var(--text-secondary)]">Net Merchandise</div>
            <div className="text-lg font-bold">{formatMoney(k.net_merchandise_value, env.currency)}</div>
          </div>
          <div className="rona-surface-alt rounded-xl p-3">
            <div className="font-sans text-[var(--text-secondary)]">Valid Orders</div>
            <div className="text-lg font-bold">{k.valid_orders}</div>
          </div>
          <div className="rona-surface-alt rounded-xl p-3">
            <div className="font-sans text-[var(--text-secondary)]">Repeat Rate</div>
            <div className="text-lg font-bold">{k.repeat_purchase_rate_pct}%</div>
          </div>
        </div>
        <ul className="space-y-2 text-xs leading-relaxed">
          {(env.data.briefing || []).map((b: string, i: number) => (
            <li key={i}>• {b}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
