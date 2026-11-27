"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function UpliftModelingPage() {
  const { datasetId, setDatasetId, datasets } = useRona();
  const [outcome, setOutcome] = useState<"auto" | "conversion" | "visit">("auto");
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiGet<ProvenanceEnvelope>(`/api/v1/growth/uplift?dataset_id=${encodeURIComponent(datasetId)}&outcome=${outcome}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, outcome]);

  const d = env?.data;
  const criteoReady = datasets.some((x) => x.dataset_id === "criteo_uplift" && x.status === "ready");
  const qini = d?.qini_curves || {};
  const learnerNames = Object.keys(qini);
  const firstCurve = learnerNames.length > 0 ? qini[learnerNames[0]] : [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Uplift Modeling & Heterogeneous Treatment Effects"
        subtitle="Compares S-Learner, T-Learner, X-Learner, and Doubly Robust (AIPW) CATE estimators via Qini Curves & AUUC."
        moduleColor="var(--pastel-blush)"
      />

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Fitting S/T/X and Doubly Robust AIPW uplift estimators...</div>
      ) : !d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <h2 className="text-base font-bold">Randomized Treatment Data Required</h2>
          <p className="text-xs text-[var(--text-secondary)]">
            {env?.warnings?.[0] || "Observational purchase tables lack randomized treatment assignments."}
          </p>
          <div className="flex flex-wrap gap-2">
            {criteoReady && (
              <button type="button" onClick={() => setDatasetId("criteo_uplift")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
                Switch to Criteo Uplift Sample
              </button>
            )}
            <button type="button" onClick={() => setDatasetId("synthetic_commerce")} className="rounded-xl border border-[var(--border-hairline)] px-4 py-2 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
              Switch to Synthetic Commerce Studio (3,000 Randomized Subjects)
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="rona-card flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4 text-xs">
            <span>
              Active Target Outcome: <strong className="font-mono-num uppercase text-[#C4481B]">{d.target_outcome || "conversion"}</strong>
            </span>
            <div className="flex items-center gap-2">
              {(["auto", "conversion", "visit"] as const).map((o) => (
                <button
                  key={o}
                  type="button"
                  onClick={() => setOutcome(o)}
                  className={`rounded-lg border px-2.5 py-1 font-semibold capitalize ${outcome === o ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}
                >
                  {o}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {(d.learners || []).map((l: any) => (
              <div key={l.learner} className="rona-card rounded-2xl p-4">
                <div className="text-xs font-bold text-[var(--text-secondary)]">{l.learner}</div>
                <div className="font-mono-num mt-1 text-2xl font-bold">AUUC {l.auuc}</div>
                <div className="font-mono-num mt-1 text-[11px] text-[var(--text-secondary)]">
                  Top-20% ATE: {l.top_20pct_ate} · Mean CATE: {l.mean_cate}
                </div>
              </div>
            ))}
          </div>

          <EChartBox
            title={`Qini Cumulative Incremental Conversions Curve (Overall ATE = ${d.overall_ate})`}
            subtitle="X-axis: fraction of population targeted sorted by predicted CATE"
            tableRows={d.learners}
            exportName={`${datasetId}_uplift_qini`}
            option={{
              legend: { data: [...learnerNames, "Random Targeting"] },
              xAxis: { type: "category", data: firstCurve.map((p: any) => `${p.targeted_pct}%`) },
              yAxis: { type: "value", name: "Incremental Conversions" },
              series: [
                ...learnerNames.map((name, idx) => ({
                  name,
                  type: "line" as const,
                  smooth: true,
                  data: qini[name].map((p: any) => p.incremental_conversions),
                  itemStyle: { color: ["#F47748", "#E85C91", "#4BA37B", "#7E57C2"][idx % 4] },
                })),
                {
                  name: "Random Targeting",
                  type: "line" as const,
                  lineStyle: { type: "dashed" as const, color: "#67595C" },
                  data: firstCurve.map((p: any) => p.random_baseline),
                },
              ],
            }}
          />

          <div className="rona-surface-alt rounded-2xl p-4 text-xs text-[var(--text-secondary)]">
            <strong className="text-[var(--text-primary)]">Conceptual Response Quadrants:</strong> Targeting prioritizes expected <em>Persuadables</em> (positive CATE) over <em>Sure Things</em>, <em>Lost Causes</em>, and <em>Sleeping Dogs</em> (negative CATE). Individual counterfactual outcomes remain unobservable; policy rankings reflect conditional expectation estimates.
          </div>
        </>
      )}
    </div>
  );
}
