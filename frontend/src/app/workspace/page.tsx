"use client";

import React, { useEffect, useState } from "react";
import { BookmarkPlus, Download, Info, RefreshCw } from "lucide-react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { API_BASE, apiGet, apiPost, formatMoney, formatNum, ProvenanceEnvelope } from "@/lib/api";
import { exportJson, exportRowsCsv } from "@/lib/export";
import { tr } from "@/lib/i18n";

export default function OverviewPage() {
  const { datasetId, lang } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setErr(null);
    apiGet<ProvenanceEnvelope>(`/api/v1/bi/overview?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  }, [datasetId]);

  const pinOverview = async () => {
    if (!env) return;
    await apiPost("/api/v1/favorites", {
      item_type: "overview_snapshot",
      title: `${env.dataset_name} — Executive Overview`,
      route: "/workspace",
      payload: env.data.kpis,
      note: `GMV ${formatMoney(env.data.kpis.gmv, env.currency)} across ${env.data.kpis.valid_orders} valid orders.`,
    });
    setSavedNotice("Pinned to Favorites");
    setTimeout(() => setSavedNotice(null), 2500);
  };

  if (loading) {
    return <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Loading empirical KPIs from DuckDB warehouse...</div>;
  }
  if (err || !env) {
    return <div className="rona-card rounded-2xl p-8 text-sm text-red-600">Failed to load overview: {err}</div>;
  }

  const k = env.data.kpis;
  const cur = env.currency;

  const kpiCards = [
    { label: "Gross Merchandise Value (GMV)", value: formatMoney(k.gmv, cur), sub: k.gmv_mom_pct !== null ? `Latest MoM: ${k.gmv_mom_pct > 0 ? "+" : ""}${k.gmv_mom_pct}%` : "Includes freight", bg: "var(--pastel-butter)", ink: "var(--pastel-butter-ink)", def: env.data.kpi_definitions.gmv },
    { label: "Net Merchandise Value", value: formatMoney(k.net_merchandise_value, cur), sub: `${formatNum(k.valid_orders)} valid orders`, bg: "var(--pastel-peach)", ink: "var(--pastel-peach-ink)", def: env.data.kpi_definitions.net_merchandise_value },
    { label: "Platform Revenue", value: k.platform_revenue !== null ? formatMoney(k.platform_revenue, cur) : tr(lang, "unavailable_source"), sub: k.contribution_margin !== null ? `Margin: ${formatMoney(k.contribution_margin, cur)}` : "GMV is never treated as revenue", bg: "var(--bg-secondary)", ink: "var(--text-primary)" },
    { label: "Average Order Value (AOV)", value: formatMoney(k.aov, cur), sub: `Cancel rate: ${k.cancellation_rate_pct}%`, bg: "var(--pastel-mint)", ink: "var(--pastel-mint-ink)" },
    { label: "Identified Buyers & Repeat Rate", value: `${k.repeat_purchase_rate_pct}%`, sub: `${formatNum(k.active_identified_customers)} active · ${k.inactive_90d_rate_pct}% >90d inactive`, bg: "var(--pastel-lavender)", ink: "var(--pastel-lavender-ink)", def: env.data.kpi_definitions.repeat_purchase_rate_pct },
    { label: "Delivery & Review Quality", value: k.punctuality_rate_pct !== null ? `${k.punctuality_rate_pct}% on-time` : (k.avg_review_score !== null ? `${k.avg_review_score} / 5.0` : tr(lang, "unavailable_source")), sub: k.avg_delivery_days !== null ? `Avg ${k.avg_delivery_days}d · ${k.avg_review_score ?? "—"}★ (${formatNum(k.review_count)})` : "Transaction-only source", bg: "var(--pastel-pool)", ink: "var(--pastel-pool-ink)" },
  ];

  const trend = env.data.monthly_trend || [];
  const cats = env.data.top_categories || [];

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title={tr(lang, "nav_overview")}
        subtitle="Verified commercial health, customer retention balance, and automated statistical briefing."
        moduleColor="var(--pastel-butter)"
      />

      <div className="flex flex-wrap items-center justify-end gap-2">
        {savedNotice && <span className="text-xs font-semibold text-[var(--pastel-mint-ink)]">{savedNotice}</span>}
        <button type="button" onClick={pinOverview} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
          <BookmarkPlus className="h-3.5 w-3.5" />
          <span>Pin Snapshot</span>
        </button>
        <button type="button" onClick={() => exportRowsCsv(trend, `${datasetId}_monthly_trend.csv`)} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
          <Download className="h-3.5 w-3.5" />
          <span>Trend CSV</span>
        </button>
        <button type="button" onClick={() => exportJson(env, `${datasetId}_overview.json`)} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
          <span>JSON</span>
        </button>
        <a href={`${API_BASE}/api/v1/data/export/xlsx?dataset_id=${encodeURIComponent(datasetId)}`} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]">
          <span>Export XLSX</span>
        </a>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {kpiCards.map((card) => (
          <div key={card.label} className="rona-card rounded-2xl p-4">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-[var(--text-secondary)]">{card.label}</span>
              <span className="h-2.5 w-2.5 rounded-full border border-[var(--border-hairline)]" style={{ backgroundColor: card.bg }} />
            </div>
            <div className="font-mono-num mt-2 text-2xl font-bold text-[var(--text-primary)]">{card.value}</div>
            <div className="mt-1 text-xs text-[var(--text-secondary)]">{card.sub}</div>
            {card.def && (
              <div className="mt-2 flex items-start gap-1 text-[11px] text-[var(--text-secondary)] opacity-85">
                <Info className="mt-0.5 h-3 w-3 shrink-0" />
                <span>{card.def}</span>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Automated Statistical Briefing */}
      <div className="rona-surface-alt rounded-2xl p-5">
        <div className="flex items-center justify-between">
          <h2 className="font-editorial text-lg font-bold">Automated Business Briefing (Rule-Based Statistical Digest)</h2>
          <span className="font-mono-num text-[11px] text-[var(--text-secondary)]">Zero LLM Fabrication</span>
        </div>
        <ul className="mt-3 space-y-1.5 text-xs leading-relaxed text-[var(--text-primary)]">
          {(env.data.briefing || []).map((line: string, i: number) => (
            <li key={i} className="flex items-start gap-2">
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#F47748]" />
              <span>{line}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <EChartBox
            title="Monthly GMV & Active Identified Customers"
            subtitle={`Grain: Calendar Month (${cur || "Currency"})`}
            exportName={`${datasetId}_monthly_gmv`}
            tableRows={trend}
            option={{
              legend: { data: ["GMV", "Active Buyers"] },
              xAxis: { type: "category", data: trend.map((r: any) => r.period) },
              yAxis: [
                { type: "value", name: cur || "GMV" },
                { type: "value", name: "Buyers" },
              ],
              series: [
                { name: "GMV", type: "bar", data: trend.map((r: any) => Number(r.gmv || 0).toFixed(2)), itemStyle: { color: "#F47748", borderRadius: [6, 6, 0, 0] } },
                { name: "Active Buyers", type: "line", yAxisIndex: 1, smooth: true, data: trend.map((r: any) => Number(r.active_customers || 0)), itemStyle: { color: "#382A32" }, lineStyle: { width: 2.5, color: "#E85C91" } },
              ],
            }}
          />
        </div>
        <div className="lg:col-span-5">
          <EChartBox
            title="Top Merchandise Categories"
            subtitle="Net merchandise value excluding cancellations"
            exportName={`${datasetId}_top_categories`}
            tableRows={cats}
            option={{
              xAxis: { type: "value" },
              yAxis: { type: "category", data: [...cats].reverse().map((c: any) => c.category), axisLabel: { width: 110, overflow: "truncate" } },
              series: [
                {
                  name: "Merchandise Value",
                  type: "bar",
                  data: [...cats].reverse().map((c: any) => Number(c.merchandise_value || 0).toFixed(2)),
                  itemStyle: { color: "#B8EBD1", borderColor: "#125438", borderWidth: 1, borderRadius: [0, 6, 6, 0] },
                },
              ],
            }}
          />
        </div>
      </div>
    </div>
  );
}
