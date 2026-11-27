"use client";

import React, { useState } from "react";
import { Play } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { apiPost } from "@/lib/api";
import { downloadBlob, exportJson, exportRowsCsv, rowsToLatexTable } from "@/lib/export";

const PRESETS = [
  {
    label: "Dataset GMV Summary",
    sql: "SELECT dataset_id, COUNT(*) AS valid_orders, ROUND(SUM(net_merchandise_value), 2) AS net_merchandise FROM fact_orders WHERE NOT is_cancelled GROUP BY dataset_id ORDER BY valid_orders DESC",
  },
  {
    label: "Top SKUs in Active Dataset",
    sql: "SELECT p.category_name, p.product_name, SUM(i.quantity) AS units, ROUND(SUM(i.gross_amount), 2) AS sales FROM fact_order_items i JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key WHERE i.dataset_id = 'uci_retail_ii' AND NOT i.is_cancelled GROUP BY 1, 2 ORDER BY sales DESC LIMIT 20",
  },
  {
    label: "Olist State Delivery Speed",
    sql: "SELECT dest_state, COUNT(*) AS shipments, ROUND(AVG(total_delivery_days), 2) AS avg_days, ROUND(AVG(CASE WHEN is_late THEN 1.0 ELSE 0.0 END)*100, 1) AS late_pct FROM fact_shipments WHERE dataset_id = 'olist_brazil' GROUP BY 1 ORDER BY shipments DESC LIMIT 15",
  },
  {
    label: "Synthetic Funnel Conversion",
    sql: "SELECT event_name, COUNT(DISTINCT session_id) AS sessions, COUNT(*) AS events FROM fact_events WHERE dataset_id = 'synthetic_commerce' GROUP BY 1 ORDER BY sessions DESC",
  },
];

export default function SqlWorkspacePage() {
  const { datasetId } = useRona();
  const [sql, setSql] = useState(PRESETS[0].sql);
  const [res, setRes] = useState<{ columns: string[]; rows: Record<string, unknown>[]; row_count: number } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const runQuery = async () => {
    setErr(null);
    try {
      const out = await apiPost("/api/v1/data/sql", { sql, limit: 200 });
      setRes(out);
    } catch (e: any) {
      setErr(e.message);
      setRes(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="font-editorial text-2xl font-bold">Read-Only DuckDB SQL Workspace</h1>
            <p className="text-xs text-[var(--text-secondary)]">Single-statement SELECT / WITH only; DDL, DML, COPY, PRAGMA, and file-reader functions are strictly blocked.</p>
          </div>
          <span className="font-mono-num text-xs text-[var(--text-secondary)]">Active filter hint: dataset_id = &apos;{datasetId}&apos;</span>
        </div>

        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button key={p.label} type="button" onClick={() => setSql(p.sql)} className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-semibold hover:border-[#F47748]">
              {p.label}
            </button>
          ))}
        </div>

        <textarea
          rows={5}
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          className="font-mono-num w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] p-3 text-xs outline-none"
        />

        <div className="flex flex-wrap items-center justify-between gap-2">
          <button type="button" onClick={runQuery} className="inline-flex items-center gap-1.5 rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            <Play className="h-3.5 w-3.5" /> Execute Query
          </button>

          {res && res.rows.length > 0 && (
            <div className="flex gap-2 text-xs">
              <button type="button" onClick={() => exportRowsCsv(res.rows, "rona_sql_export.csv")} className="rounded-lg border border-[var(--border-hairline)] px-3 py-1 font-semibold">CSV</button>
              <button type="button" onClick={() => exportJson(res.rows, "rona_sql_export.json")} className="rounded-lg border border-[var(--border-hairline)] px-3 py-1 font-semibold">JSON</button>
              <button type="button" onClick={() => downloadBlob(rowsToLatexTable(res.rows), "rona_table.tex", "text/plain")} className="rounded-lg border border-[var(--border-hairline)] px-3 py-1 font-semibold">LaTeX</button>
            </div>
          )}
        </div>

        {err && <div className="rounded-xl border border-red-400 bg-red-50 p-3 text-xs font-semibold text-red-800">{err}</div>}
      </div>

      {res && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <div className="mb-2 font-mono-num text-xs text-[var(--text-secondary)]">Returned {res.row_count} rows</div>
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                {res.columns.map((c) => <th key={c} className="px-3 py-2">{c}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {res.rows.map((r, i) => (
                <tr key={i}>
                  {res.columns.map((c) => <td key={c} className="px-3 py-1.5 whitespace-nowrap">{String(r[c] ?? "NULL")}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
