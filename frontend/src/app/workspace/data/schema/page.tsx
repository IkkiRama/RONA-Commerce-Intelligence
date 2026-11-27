"use client";

import React, { useEffect, useState } from "react";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatNum } from "@/lib/api";

export default function SchemaExplorerPage() {
  const { datasetId } = useRona();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/v1/data/schema?dataset_id=${encodeURIComponent(datasetId)}`).then(setData).catch(() => setData(null));
  }, [datasetId]);

  if (!data) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Inspecting DuckDB warehouse catalog...</div>;

  const tables = Object.entries(data.schema || {}) as [string, any[]][];

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Warehouse Star Schema Explorer</h1>
        <p className="text-xs text-[var(--text-secondary)]">Row counts shown for active dataset <code className="font-mono-num font-bold">{datasetId}</code>. Separate fact grains prevent fan-out joins.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {tables.map(([tbl, cols]) => (
          <div key={tbl} className="rona-card rounded-2xl p-4 space-y-2">
            <div className="flex items-center justify-between border-b border-[var(--border-hairline)] pb-2">
              <span className="font-mono-num text-sm font-bold">{tbl}</span>
              {data.row_counts[tbl] !== undefined && (
                <span className="rounded-full bg-[var(--pastel-lavender)] px-2 py-0.5 font-mono-num text-[11px] font-bold text-[var(--pastel-lavender-ink)]">
                  {formatNum(data.row_counts[tbl])} rows
                </span>
              )}
            </div>
            <ul className="max-h-56 overflow-y-auto space-y-1 text-[11px] font-mono-num">
              {cols.map((c) => (
                <li key={c.column} className="flex justify-between">
                  <span className="text-[var(--text-primary)]">{c.column}</span>
                  <span className="text-[var(--text-secondary)]">{c.type}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
