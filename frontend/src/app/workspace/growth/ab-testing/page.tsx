"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiPost, ProvenanceEnvelope } from "@/lib/api";

export default function AbTestingPage() {
  const { datasetId } = useRona();
  const [baseline, setBaseline] = useState(0.08);
  const [mdePct, setMdePct] = useState(15);
  const [dailyTraffic, setDailyTraffic] = useState(2000);
  const [ssRes, setSsRes] = useState<any>(null);

  const [useWarehouse, setUseWarehouse] = useState(true);
  const [ctrlN, setCtrlN] = useState(2500);
  const [ctrlConv, setCtrlConv] = useState(200);
  const [trtN, setTrtN] = useState(2500);
  const [trtConv, setTrtConv] = useState(245);
  const [abEnv, setAbEnv] = useState<ProvenanceEnvelope | null>(null);

  const calcSampleSize = () => {
    apiPost("/api/v1/growth/ab-testing/sample-size", {
      baseline_rate: baseline,
      mde_relative_pct: mdePct,
      daily_traffic: dailyTraffic,
    }).then(setSsRes);
  };

  const analyzeExp = () => {
    apiPost<ProvenanceEnvelope>("/api/v1/growth/ab-testing/analyze", {
      dataset_id: datasetId,
      use_warehouse_experiment: useWarehouse,
      control_n: useWarehouse ? null : ctrlN,
      control_conv: useWarehouse ? null : ctrlConv,
      treatment_n: useWarehouse ? null : trtN,
      treatment_conv: useWarehouse ? null : trtConv,
    }).then(setAbEnv);
  };

  useEffect(() => {
    calcSampleSize();
    analyzeExp();
  }, [datasetId]);

  const d = abEnv?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={abEnv}
        title="A/B Testing & Experimentation Lab"
        subtitle="Sample size & MDE planner, Pearson SRM integrity check, Two-proportion Z-test, CUPED variance reduction, O'Brien-Fleming sequential bounds & Bayesian posterior."
        moduleColor="var(--pastel-blush)"
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Sample Size Planner */}
        <div className="rona-card rounded-2xl p-5 lg:col-span-4 space-y-3 text-xs">
          <h2 className="text-sm font-bold">Power &amp; Duration Planner (80% Power, α=0.05)</h2>
          <div>
            <label className="block font-semibold">Baseline Conversion Rate</label>
            <input type="number" step="0.01" value={baseline} onChange={(e) => setBaseline(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
          </div>
          <div>
            <label className="block font-semibold">Minimum Detectable Relative Lift (%)</label>
            <input type="number" value={mdePct} onChange={(e) => setMdePct(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
          </div>
          <div>
            <label className="block font-semibold">Daily Eligible Traffic</label>
            <input type="number" value={dailyTraffic} onChange={(e) => setDailyTraffic(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num" />
          </div>
          <button type="button" onClick={calcSampleSize} className="w-full rounded-xl bg-[#382A32] py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
            Calculate Sample Size
          </button>
          {ssRes && (
            <div className="rona-surface-alt rounded-xl p-3 font-mono-num space-y-1">
              <div>Per Variant: <strong>{ssRes.n_per_variant.toLocaleString()}</strong></div>
              <div>Total Needed: <strong>{ssRes.total_sample_required.toLocaleString()}</strong></div>
              <div>Est. Duration: <strong>{ssRes.estimated_days} days</strong></div>
            </div>
          )}
        </div>

        {/* Experiment Analyzer Controls */}
        <div className="rona-card rounded-2xl p-5 lg:col-span-8 space-y-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold">Experiment Evaluator</h2>
            <label className="inline-flex items-center gap-2 font-semibold">
              <input type="checkbox" checked={useWarehouse} onChange={(e) => setUseWarehouse(e.target.checked)} />
              <span>Use Warehouse Randomized Experiment (if available)</span>
            </label>
          </div>

          {!useWarehouse && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 font-mono-num">
              <div>
                <label className="block font-sans">Control N</label>
                <input type="number" value={ctrlN} onChange={(e) => setCtrlN(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-2 py-1.5" />
              </div>
              <div>
                <label className="block font-sans">Control Conv</label>
                <input type="number" value={ctrlConv} onChange={(e) => setCtrlConv(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-2 py-1.5" />
              </div>
              <div>
                <label className="block font-sans">Treatment N</label>
                <input type="number" value={trtN} onChange={(e) => setTrtN(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-2 py-1.5" />
              </div>
              <div>
                <label className="block font-sans">Treatment Conv</label>
                <input type="number" value={trtConv} onChange={(e) => setTrtConv(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-2 py-1.5" />
              </div>
            </div>
          )}

          <button type="button" onClick={analyzeExp} className="rounded-xl bg-[#C4481B] px-4 py-2 font-bold text-white">
            Run Statistical Evaluation
          </button>

          {d && (
            <div className="space-y-4">
              <div className={`flex items-center gap-2 rounded-xl border p-3 ${d.srm.srm_detected ? "border-red-500 bg-red-50 text-red-900" : "border-[#8CD7B2] bg-[var(--pastel-mint)] text-[var(--pastel-mint-ink)]"}`}>
                {d.srm.srm_detected ? <AlertTriangle className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4" />}
                <span>
                  SRM Integrity Check: χ² = <strong className="font-mono-num">{d.srm.chi2}</strong>, p = <strong className="font-mono-num">{d.srm.p_value}</strong> ({d.srm.srm_detected ? "MISMATCH DETECTED" : "Balanced Assignment"})
                </span>
              </div>

              <div className="grid gap-3 sm:grid-cols-3 font-mono-num">
                <div className="rona-surface-alt rounded-xl p-3">
                  <div className="font-sans text-[11px] text-[var(--text-secondary)]">Relative Lift &amp; p-value</div>
                  <div className="mt-1 text-lg font-bold">{d.frequentist.relative_lift_pct > 0 ? "+" : ""}{d.frequentist.relative_lift_pct}%</div>
                  <div className="text-[11px]">p = {d.frequentist.p_value} (Holm: {d.frequentist.holm_adjusted_p})</div>
                </div>
                <div className="rona-surface-alt rounded-xl p-3">
                  <div className="font-sans text-[11px] text-[var(--text-secondary)]">Bayesian P(Treatment &gt; Control)</div>
                  <div className="mt-1 text-lg font-bold">{(d.bayesian.prob_treatment_beats_control * 100).toFixed(1)}%</div>
                  <div className="text-[11px]">95% CrI: [{d.bayesian.credible_interval_95[0]}, {d.bayesian.credible_interval_95[1]}]</div>
                </div>
                <div className="rona-surface-alt rounded-xl p-3">
                  <div className="font-sans text-[11px] text-[var(--text-secondary)]">CUPED Variance Reduction</div>
                  <div className="mt-1 text-lg font-bold">{d.cuped ? `${d.cuped.variance_reduction_pct}%` : "N/A (Needs Covariate)"}</div>
                  {d.cuped && <div className="text-[11px]">CUPED p = {d.cuped.cuped_p_value} vs raw {d.cuped.raw_p_value}</div>}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {d?.sequential_boundaries && (
        <EChartBox
          title="O'Brien-Fleming Sequential α-Spending Boundaries (Peeking Protection)"
          tableRows={d.sequential_boundaries}
          option={{
            legend: { data: ["|OBF Boundary Z|", "|Observed Z|"] },
            xAxis: { type: "category", data: d.sequential_boundaries.map((s: any) => `${s.information_fraction * 100}% Info`) },
            yAxis: { type: "value", name: "Z-Score" },
            series: [
              { name: "|OBF Boundary Z|", type: "line", data: d.sequential_boundaries.map((s: any) => s.obf_z_boundary), itemStyle: { color: "#E85C91" } },
              { name: "|Observed Z|", type: "line", data: d.sequential_boundaries.map((s: any) => Math.abs(s.observed_z_scaled)), itemStyle: { color: "#F47748" } },
            ],
          }}
        />
      )}
    </div>
  );
}
