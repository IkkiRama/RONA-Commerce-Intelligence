"use client";

import React from "react";
import { API_BASE } from "@/lib/api";

export default function DocsMethodologyPage() {
  const glossary = [
    { term: "GMV vs Platform Revenue", body: "GMV sums merchandise value plus freight on non-cancelled orders. Platform revenue & contribution margin are only populated when empirically present (Synthetic Commerce Studio); never inferred from GMV." },
    { term: "Non-Contractual Inactivity vs Churn", body: "In retail without subscriptions, temporary silence cannot be proven permanent. RONA predicts inactivity over an explicit future horizon (T_cutoff, T_cutoff + H] with calibrated probabilities." },
    { term: "Immature Cohorts", body: "Acquisition cohort cells whose follow-up month exceeds the dataset's max date are rendered as Immature (null), preventing artificial 0% retention drops." },
    { term: "CUPED Variance Reduction", body: "Uses pre-experiment covariate X to adjust Y_cuped = Y - theta*(X - mean(X)), increasing statistical power without biasing treatment effect estimates." },
    { term: "SRM Integrity Check", body: "Pearson chi-square goodness-of-fit test on control/treatment counts. p < 0.001 indicates broken randomization or logging bias." },
  ];

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-2xl font-bold">Methodology, Glossary &amp; OpenAPI Reference</h1>
          <p className="text-xs text-[var(--text-secondary)]">Scientific integrity guarantees, analytical grain definitions, and live FastAPI Swagger documentation.</p>
        </div>
        <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer" className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
          Open FastAPI Swagger (/docs) →
        </a>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {glossary.map((g) => (
          <div key={g.term} className="rona-card rounded-2xl p-5 space-y-1.5">
            <h2 className="text-sm font-bold">{g.term}</h2>
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">{g.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
