"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { apiGet } from "@/lib/api";

export default function DataQualityPage() {
  const [reports, setReports] = useState<any[]>([]);

  useEffect(() => {
    apiGet("/api/v1/data/quality").then((r) => setReports(r.reports || [])).catch(() => setReports([]));
  }, []);

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Data Quality &amp; Grain Reconciliation Suite</h1>
        <p className="text-xs text-[var(--text-secondary)]">Verifies unique order keys, order-to-item gross sum reconciliation, timestamp monotonicity, and anonymous buyer disclosures.</p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {reports.map((rep) => (
          <div key={rep.dataset_id} className="rona-card rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold">{rep.name}</h2>
                <span className="font-mono-num text-[11px] text-[var(--text-secondary)]">{rep.dataset_id}</span>
              </div>
              <ProvenanceBadge mode={rep.provenance_mode} />
            </div>

            <div className="space-y-2 text-xs">
              {rep.checks.map((c: any) => (
                <div key={c.check} className="rona-surface-alt flex items-start justify-between gap-2 rounded-xl p-3">
                  <div className="flex items-start gap-2">
                    {c.passed ? <CheckCircle2 className="mt-0.5 h-4 w-4 text-[#125438]" /> : <XCircle className="mt-0.5 h-4 w-4 text-red-600" />}
                    <div>
                      <div className="font-mono-num font-bold">{c.check}</div>
                      <div className="text-[11px] text-[var(--text-secondary)]">{c.detail}</div>
                    </div>
                  </div>
                  <span className="font-mono-num font-bold">{String(c.value)}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
