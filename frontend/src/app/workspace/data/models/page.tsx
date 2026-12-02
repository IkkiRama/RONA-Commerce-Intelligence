"use client";

import React, { useEffect, useState } from "react";
import { Play } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { apiGet, apiPost } from "@/lib/api";

function formatMetrics(metrics: Record<string, any> | undefined): string {
  if (!metrics) return "-";
  const keys = ["roc_auc", "pr_auc", "brier_score", "gbdt_mae", "bgnbd_mae"];
  const picked = keys.filter((k) => metrics[k] !== undefined && metrics[k] !== null);
  if (picked.length > 0) {
    return picked.map((k) => `${k}=${metrics[k]}`).join(" · ");
  }
  return Object.entries(metrics)
    .slice(0, 3)
    .map(([k, v]) => `${k}=${v}`)
    .join(" · ");
}

export default function ModelLabRegistryPage() {
  const { datasetId, adminToken } = useRona();
  const [registry, setRegistry] = useState<any[]>([]);
  const [drift, setDrift] = useState<any>(null);
  const [taskType, setTaskType] = useState<"churn_inactivity" | "clv">("churn_inactivity");
  const [algorithm, setAlgorithm] = useState("lightgbm");
  const [horizonDays, setHorizonDays] = useState(90);
  const [training, setTraining] = useState(false);
  const [latestTrain, setLatestTrain] = useState<any>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    apiGet(`/api/v1/mlops/registry?dataset_id=${encodeURIComponent(datasetId)}`).then((r) => setRegistry(r.models || [])).catch(() => setRegistry([]));
    apiGet(`/api/v1/mlops/drift?dataset_id=${encodeURIComponent(datasetId)}`).then(setDrift).catch(() => setDrift(null));
  };

  useEffect(() => {
    load();
  }, [datasetId]);

  const trainCandidate = async () => {
    setTraining(true);
    setMsg(null);
    try {
      const res = await apiPost("/api/v1/mlops/train", {
        dataset_id: datasetId,
        task_type: taskType,
        algorithm: taskType === "clv" ? "bgnbd_gamma_gamma_gbdt" : algorithm,
        horizon_days: horizonDays,
        promote: false,
      });
      setLatestTrain(res);
      setMsg(`Registered candidate ${res.registered.model_id} (${res.algorithm}, H=${res.horizon_days}d).`);
      load();
    } catch (e: any) {
      setMsg(`Training unavailable: ${e.message}`);
    } finally {
      setTraining(false);
    }
  };

  const promote = async (id: string) => {
    setMsg(null);
    try {
      await apiPost(`/api/v1/mlops/registry/${id}/promote`, {}, { "X-RONA-Admin-Token": adminToken });
      setMsg(`Promoted ${id} to Champion.`);
      load();
    } catch (e: any) {
      setMsg(`Admin required: ${e.message} (Set token in System → Settings).`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="font-editorial text-2xl font-bold">Model Lab, Registry &amp; Drift Monitor</h1>
            <p className="text-xs text-[var(--text-secondary)]">Train bounded temporal candidates, compare metrics side-by-side against Champion, monitor PSI/KS drift, and promote.</p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              value={taskType}
              aria-label="Task type"
              onChange={(e) => {
                const v = e.target.value as "churn_inactivity" | "clv";
                setTaskType(v);
                if (v === "clv") setHorizonDays(180);
                else setHorizonDays(90);
              }}
              className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-semibold"
            >
              <option value="churn_inactivity">Churn / Inactivity</option>
              <option value="clv">BG/NBD + GBDT CLV</option>
            </select>
            {taskType === "churn_inactivity" && (
              <select
                value={algorithm}
                aria-label="Algorithm"
                onChange={(e) => setAlgorithm(e.target.value)}
                className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-semibold"
              >
                <option value="lightgbm">LightGBM (Calibrated)</option>
                <option value="xgboost">XGBoost (Calibrated)</option>
                <option value="random_forest">Random Forest</option>
                <option value="logistic">Logistic Baseline</option>
              </select>
            )}
            <select
              value={horizonDays}
              aria-label="Horizon days"
              onChange={(e) => setHorizonDays(Number(e.target.value))}
              className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 font-mono-num font-semibold"
            >
              <option value={60}>H=60d</option>
              <option value={90}>H=90d</option>
              <option value={180}>H=180d</option>
            </select>
            <button
              type="button"
              onClick={trainCandidate}
              disabled={training}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#5B3C88] px-4 py-1.5 font-bold text-white"
            >
              <Play className="h-3.5 w-3.5" />
              <span>{training ? "Training..." : "Train Candidate"}</span>
            </button>
          </div>
        </div>
        {msg && <div className="mt-3 text-xs font-semibold text-[#C4481B]">{msg}</div>}
      </div>

      {latestTrain && (
        <div className="rona-card rounded-2xl p-5">
          <h2 className="text-sm font-bold">Latest Candidate vs Active Champion ({latestTrain.task_type})</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 text-xs">
            <div className="rona-surface-alt rounded-xl p-3">
              <div className="font-bold">New Candidate: <span className="font-mono-num">{latestTrain.registered.model_id}</span></div>
              <div className="mt-1 text-[var(--text-secondary)]">Algorithm: {latestTrain.algorithm} · Cutoff: <span className="font-mono-num">{latestTrain.cutoff_date}</span></div>
              <div className="mt-2 font-mono-num font-semibold">{formatMetrics(latestTrain.metrics)}</div>
            </div>
            <div className="rona-surface-alt rounded-xl p-3">
              <div className="font-bold">
                Current Champion: <span className="font-mono-num">{latestTrain.current_champion ? latestTrain.current_champion.model_id : "None promoted yet"}</span>
              </div>
              <div className="mt-1 text-[var(--text-secondary)]">
                {latestTrain.current_champion ? `Algorithm: ${latestTrain.current_champion.algorithm} · ${latestTrain.current_champion.version}` : "Promote any candidate below with Admin Token."}
              </div>
              <div className="mt-2 font-mono-num font-semibold">
                {latestTrain.current_champion ? formatMetrics(latestTrain.current_champion.metrics) : "-"}
              </div>
            </div>
          </div>
        </div>
      )}

      {drift?.supported && (
        <div className="rona-card rounded-2xl p-5 overflow-x-auto">
          <h2 className="text-sm font-bold">Feature Distribution Drift (Early Cohort n={drift.ref_n} vs Recent Cohort n={drift.cur_n})</h2>
          <table className="mt-3 w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Feature</th>
                <th className="px-3 py-2">Ref Mean</th>
                <th className="px-3 py-2">Current Mean</th>
                <th className="px-3 py-2">PSI</th>
                <th className="px-3 py-2">KS Stat</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {drift.features.map((f: any) => (
                <tr key={f.feature}>
                  <td className="px-3 py-2 font-semibold">{f.feature}</td>
                  <td className="px-3 py-2">{f.ref_mean}</td>
                  <td className="px-3 py-2">{f.cur_mean}</td>
                  <td className="px-3 py-2">{f.psi}</td>
                  <td className="px-3 py-2">{f.ks_stat}</td>
                  <td className="px-3 py-2 font-sans font-semibold">{f.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <h2 className="text-sm font-bold">Model Registry ({registry.length} versions)</h2>
        {registry.length === 0 ? (
          <p className="mt-2 text-xs text-[var(--text-secondary)]">Train a candidate above or run Churn Prediction / CLV Modeling to log versioned models for this dataset.</p>
        ) : (
          <table className="mt-3 w-full text-left text-xs">
            <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">Model ID</th>
                <th className="px-3 py-2">Task</th>
                <th className="px-3 py-2">Algorithm</th>
                <th className="px-3 py-2">Version</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Metrics</th>
                <th className="px-3 py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {registry.map((m) => (
                <tr key={m.model_id}>
                  <td className="px-3 py-2">{m.model_id}</td>
                  <td className="px-3 py-2 font-sans">{m.task_type}</td>
                  <td className="px-3 py-2">{m.algorithm}</td>
                  <td className="px-3 py-2">{m.version}</td>
                  <td className="px-3 py-2 font-sans font-bold">
                    <span className={`inline-block rounded-full px-2 py-0.5 text-[11px] ${m.is_champion ? "bg-[#B8EBD1] text-[#173E2B]" : "bg-[var(--bg-secondary)]"}`}>
                      {m.is_champion ? "Champion" : "Candidate"}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-[11px]">{formatMetrics(m.metrics)}</td>
                  <td className="px-3 py-2">
                    <button type="button" onClick={() => promote(m.model_id)} className="rounded-lg border border-[var(--border-hairline)] px-2.5 py-1 font-sans text-xs font-semibold hover:bg-[var(--bg-secondary)]">
                      Promote
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
