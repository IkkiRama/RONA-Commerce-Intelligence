"use client";

import React, { useEffect, useState } from "react";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatNum } from "@/lib/api";

const RELEASES = [
  {
    version: "v1.0.0",
    date: "2026-11-28",
    notes: [
      "Added verified commerce webhooks (POST /api/v1/webhooks/commerce with HMAC-SHA256 X-RONA-Signature, PII scrubbing, and event_id deduplication).",
      "Added DuckDB snapshot backup/rollback controls and persistent sync schedules in System -> Data Sync.",
      "Added interactive Model Lab candidate trainer (POST /api/v1/mlops/train) with Champion comparison in /workspace/data/models.",
      "Generated 3 reproducible Jupyter notebooks in notebooks/ and automated headless Playwright E2E regression tests.",
    ],
  },
  {
    version: "v0.3.0",
    date: "2026-11-27",
    notes: [
      "Added real Criteo Uplift v2.1 50k streaming experimental connector & conversion/visit outcome selector.",
      "Fixed exact Fader-Hardie-Lee BG/NBD hyp2f1 & Gamma-Gamma MLE CLV calibration.",
      "Added dedicated Product Affinity, Pricing Intelligence, Model Performance/OOD, and Status/Changelog routes (38 total workspace routes).",
      "Added multi-sheet XLSX export, vector SVG chart export, shareable ?dataset= links, and rule-based Alerts bell.",
    ],
  },
  {
    version: "v0.2.0",
    date: "2026-11-27",
    notes: [
      "Ingested empirical UCI Online Retail II (52,211 orders) and Olist Brazilian E-Commerce (99,441 orders / 98,410 PT reviews).",
      "Executed empirical benchmarks into docs/case_studies/ and created Power BI build package + Docker/CI.",
    ],
  },
  {
    version: "v0.1.0",
    date: "2026-11-27",
    notes: ["Initialized RONA modular monolith, Playful Editorial Commerce design system, and DuckDB star schema."],
  },
];

export default function ChangelogAndStatusPage() {
  const { datasetId } = useRona();
  const [status, setStatus] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/v1/system/status?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setStatus)
      .catch(() => setStatus(null));
  }, [datasetId]);

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">System Status, Feature Flags &amp; Changelog</h1>
        <p className="text-xs text-[var(--text-secondary)]">Live DuckDB warehouse footprint, connector feature flags, and release history.</p>
      </div>

      {status && (
        <>
          <div className="grid gap-4 sm:grid-cols-4 font-mono-num">
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">DuckDB Storage</div>
              <div className="mt-1 text-2xl font-bold">{status.duckdb_size_mb} MB</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Indexed Orders</div>
              <div className="mt-1 text-2xl font-bold">{formatNum(status.totals.orders)}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Order Line Items</div>
              <div className="mt-1 text-2xl font-bold">{formatNum(status.totals.order_items)}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Pseudonymous Buyers</div>
              <div className="mt-1 text-2xl font-bold">{formatNum(status.totals.customers)}</div>
            </div>
          </div>

          <div className="rona-card rounded-2xl p-5">
            <h2 className="text-sm font-bold">Active Feature Flags</h2>
            <div className="mt-3 flex flex-wrap gap-2 text-xs font-mono-num">
              {Object.entries(status.feature_flags || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 font-semibold"
                  style={{
                    backgroundColor: v ? "var(--pastel-mint)" : "var(--bg-secondary)",
                    color: v ? "var(--pastel-mint-ink)" : "var(--text-secondary)",
                  }}
                >
                  {k}: {v ? "ENABLED" : "OFF"}
                </span>
              ))}
            </div>
          </div>
        </>
      )}

      <div className="space-y-4">
        {RELEASES.map((rel) => (
          <div key={rel.version} className="rona-card rounded-2xl p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-editorial text-lg font-bold">{rel.version}</span>
              <span className="font-mono-num text-xs text-[var(--text-secondary)]">{rel.date}</span>
            </div>
            <ul className="space-y-1 text-xs text-[var(--text-secondary)]">
              {rel.notes.map((n, i) => (
                <li key={i}>• {n}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
