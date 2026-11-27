"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, CheckCircle2, Database, FlaskConical, Github, Globe, Layers, Moon, ShieldCheck, Sparkles, Sun, TrendingUp } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { CustomerStoryCollageSvg, JourneyPanoramaSvg, TangerineBrushUnderline } from "@/components/brand/CustomerStoryIllustrations";
import { apiGet, DatasetInfo, formatNum } from "@/lib/api";
import { tr } from "@/lib/i18n";

interface PulseResp {
  ready_datasets: number;
  total_orders_indexed: number;
  datasets: DatasetInfo[];
}

const PREVIEW_SEGMENTS = [
  {
    name: "Champions",
    share: "18%",
    revShare: "44%",
    cadence: "19 days",
    story: "Frequent repeat buyers across 3+ categories; respond best to early-access bundles rather than deep discounts.",
    color: "var(--pastel-mint)",
    ink: "var(--pastel-mint-ink)",
  },
  {
    name: "Potential Loyalists",
    share: "29%",
    revShare: "27%",
    cadence: "38 days",
    story: "Recent 2nd-order shoppers building habit; prime candidates for curated cross-sell & free-shipping thresholds.",
    color: "var(--pastel-peach)",
    ink: "var(--pastel-peach-ink)",
  },
  {
    name: "At-Risk Repeaters",
    share: "21%",
    revShare: "19%",
    cadence: "84 days",
    story: "Historically high spenders exceeding their personal inter-purchase interval; evaluated via calibrated survival & uplift.",
    color: "var(--pastel-butter)",
    ink: "var(--pastel-butter-ink)",
  },
];

export default function LandingPage() {
  const { lang, setLang, theme, setTheme, resolvedDark } = useRona();
  const [pulse, setPulse] = useState<PulseResp | null>(null);
  const [activeSegIdx, setActiveSegIdx] = useState(0);

  useEffect(() => {
    apiGet<PulseResp>("/api/v1/public/pulse")
      .then(setPulse)
      .catch(() => setPulse(null));
  }, []);

  const seg = PREVIEW_SEGMENTS[activeSegIdx];

  const capabilities = [
    { no: "01", title: "Executive & Sales Intelligence", desc: "GMV vs Net Merchandise Value separation, Pareto 80/20 SKU concentration, ABC×XYZ inventory matrix, and robust MAD daily anomaly detection.", tag: "Sales & Growth", bg: "var(--pastel-butter)", ink: "var(--pastel-butter-ink)", href: "/workspace" },
    { no: "02", title: "Customer 360°, RFM & Cohorts", desc: "Pseudonymous buyer timelines, K-Means/GMM/DBSCAN/Hierarchical clustering with centroid-ranked labels, and immature-aware cohort heatmaps.", tag: "Customer Story", bg: "var(--pastel-peach)", ink: "var(--pastel-peach-ink)", href: "/workspace/customers/segments" },
    { no: "03", title: "Churn/Inactivity & BG/NBD CLV", desc: "Strict point-in-time temporal cutoffs, calibrated LightGBM/XGBoost/Survival curves, SHAP attributions, and BG/NBD + Gamma-Gamma CLV.", tag: "Predictive ML", bg: "var(--pastel-lavender)", ink: "var(--pastel-lavender-ink)", href: "/workspace/customers/churn" },
    { no: "04", title: "Recommendation Lab & Market Basket", desc: "Popularity, Item-Item CF, TF-IDF Content, SVD Matrix Factorization, Sequential Markov, Hybrid ranker, and FP-Growth affinity networks.", tag: "Discovery", bg: "var(--pastel-mint)", ink: "var(--pastel-mint-ink)", href: "/workspace/recommendations/lab" },
    { no: "05", title: "A/B Experimentation & Causal Uplift", desc: "SRM chi-square checks, CUPED variance reduction, O'Brien-Fleming sequential boundaries, Bayesian posteriors, and S/T/X/AIPW Qini curves.", tag: "Causal Growth", bg: "var(--pastel-blush)", ink: "var(--pastel-blush-ink)", href: "/workspace/growth/ab-testing" },
    { no: "06", title: "Retail Ops, Geo Maps & Review NLP", desc: "ETS/LightGBM/Croston demand forecasting, checkout-time delivery risk, MapLibre regional maps, and Portuguese/ID/EN sentiment & NMF topics.", tag: "Operations", bg: "var(--pastel-pool)", ink: "var(--pastel-pool-ink)", href: "/workspace/ops/delivery" },
  ];

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Editorial Masthead */}
      <header className="sticky top-0 z-30 border-b border-[var(--border-hairline)] bg-[var(--bg-canvas)]/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-8">
          <Link href="/" className="flex items-center gap-3">
            <img src="/brand/logo-mark.svg" alt="RONA" className="h-9 w-9" />
            <div>
              <span className="font-editorial text-xl font-bold tracking-tight">RONA</span>
              <span className="ml-2 hidden text-[11px] font-semibold tracking-widest uppercase text-[var(--text-secondary)] sm:inline">
                {tr(lang, "brand_philosophy")}
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "id" : "en")}
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2.5 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]"
              aria-label="Toggle language"
            >
              <Globe className="h-3.5 w-3.5" />
              <span>{lang.toUpperCase()}</span>
            </button>
            <button
              type="button"
              onClick={() => setTheme(resolvedDark ? "light" : "dark")}
              className="rounded-lg border border-[var(--border-hairline)] p-1.5 hover:bg-[var(--bg-secondary)]"
              aria-label="Toggle color theme"
            >
              {resolvedDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              href="/workspace/system/docs"
              className="hidden items-center gap-1.5 rounded-lg border border-[var(--border-hairline)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)] md:inline-flex"
            >
              <BookOpen className="h-3.5 w-3.5" />
              <span>{tr(lang, "docs_link")}</span>
            </Link>
            <Link
              href="/workspace"
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#C4481B] px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-[#A53810]"
            >
              <span>{tr(lang, "open_workspace")}</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-8 lg:py-14">
        {/* Asymmetric Broadsheet Hero (Distinct from generic gradient + chart right banners) */}
        <section className="grid gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]">
              <span className="h-2 w-2 rounded-full bg-[#F47748]" />
              <span>{tr(lang, "hero_eyebrow")}</span>
            </div>

            <div className="space-y-2">
              <h1 className="font-editorial text-4xl font-bold leading-[1.06] tracking-tight sm:text-6xl">
                {tr(lang, "hero_title_1")}{" "}
                <span className="relative inline-block text-[#C4481B] dark:text-[#FF9A73]">
                  {tr(lang, "hero_title_2")}
                  <TangerineBrushUnderline className="mt-1 w-48 sm:w-64" />
                </span>
              </h1>
            </div>

            <p className="max-w-2xl text-base leading-relaxed text-[var(--text-secondary)] sm:text-lg">
              {tr(lang, "hero_subtitle")}
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href="/workspace"
                className="inline-flex items-center gap-2 rounded-xl bg-[#382A32] px-5 py-3 text-sm font-bold text-[#FFF9F1] hover:opacity-90 dark:bg-[#F47748] dark:text-[#20191E]"
              >
                <span>{tr(lang, "open_workspace")}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#datasets-ledger"
                className="inline-flex items-center gap-2 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-5 py-3 text-sm font-semibold hover:bg-[var(--bg-secondary)]"
              >
                <Database className="h-4 w-4 text-[#C4481B]" />
                <span>{tr(lang, "explore_datasets")}</span>
              </a>
              <Link
                href="/workspace/data/sql"
                className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              >
                <span>SQL Workspace →</span>
              </Link>
            </div>

            {/* Verified Live Warehouse Pulse Strip */}
            <div className="rona-surface-alt rounded-2xl p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                  <ShieldCheck className="h-4 w-4 text-[var(--pastel-mint-ink)]" />
                  <span>Live Warehouse Pulse (DuckDB Star Schema)</span>
                </div>
                <span className="font-mono-num text-xs text-[var(--text-secondary)]">
                  {pulse
                    ? `${pulse.ready_datasets} synced sources · ${formatNum(pulse.total_orders_indexed)} orders indexed`
                    : "Connecting to FastAPI warehouse..."}
                </span>
              </div>
              {pulse && pulse.datasets.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {pulse.datasets.map((ds) => (
                    <Link
                      key={ds.dataset_id}
                      href="/workspace"
                      className="inline-flex items-center gap-2 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 py-1.5 text-xs hover:border-[#F47748]"
                    >
                      <span className="font-semibold">{ds.name}</span>
                      <ProvenanceBadge mode={ds.provenance_mode} />
                      {ds.min_date && (
                        <span className="font-mono-num text-[11px] text-[var(--text-secondary)]">
                          {ds.min_date.slice(0, 7)} → {ds.max_date?.slice(0, 7)}
                        </span>
                      )}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rona-card rounded-3xl p-5 sm:p-6">
              <CustomerStoryCollageSvg />
              <div className="mt-4 flex items-center justify-between border-t border-[var(--border-hairline)] pt-3 text-xs text-[var(--text-secondary)]">
                <span className="font-semibold text-[var(--text-primary)]">Human-Centered Commerce Grain</span>
                <span className="font-mono-num">Order · Item · Session · Cohort</span>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Customer Segment Story Preview */}
        <section className="mt-14 rona-card rounded-3xl p-6 sm:p-8">
          <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-5 space-y-3">
              <span className="text-xs font-bold uppercase tracking-widest text-[#C4481B] dark:text-[#FF9A73]">
                Interactive Preview
              </span>
              <h2 className="font-editorial text-2xl font-bold sm:text-3xl">
                Translate RFM behavior into testable retention actions
              </h2>
              <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
                RONA ranks actual cluster centroids before assigning labels, separates temporary inactivity from confirmed churn, and tests interventions in a randomized uplift &amp; A/B lab.
              </p>
              <div className="flex flex-wrap gap-2 pt-2">
                {PREVIEW_SEGMENTS.map((item, idx) => (
                  <button
                    key={item.name}
                    type="button"
                    onClick={() => setActiveSegIdx(idx)}
                    className={`rounded-xl border px-3 py-1.5 text-xs font-semibold transition-colors ${
                      activeSegIdx === idx
                        ? "border-[#382A32] bg-[#382A32] text-[#FFF9F1] dark:border-[#F47748] dark:bg-[#F47748] dark:text-[#20191E]"
                        : "border-[var(--border-hairline)] bg-[var(--bg-secondary)] text-[var(--text-primary)]"
                    }`}
                  >
                    {item.name}
                  </button>
                ))}
              </div>
            </div>

            <div className="lg:col-span-7">
              <div
                className="rounded-2xl border border-[var(--border-hairline)] p-6"
                style={{ backgroundColor: seg.color, color: seg.ink }}
              >
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider opacity-80">Archetype Profile (Illustrative Guide)</span>
                    <h3 className="font-editorial text-2xl font-bold">{seg.name}</h3>
                  </div>
                  <Link
                    href="/workspace/customers/segments"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-white/85 px-3 py-1.5 text-xs font-bold text-[#382A32] hover:bg-white"
                  >
                    <span>Run on Real Data</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
                <p className="mt-3 text-sm leading-relaxed">{seg.story}</p>
                <div className="mt-5 grid grid-cols-3 gap-3 font-mono-num">
                  <div className="rounded-xl bg-white/75 p-3 text-[#382A32]">
                    <div className="text-[11px] opacity-75">Buyer Share</div>
                    <div className="text-lg font-bold">{seg.share}</div>
                  </div>
                  <div className="rounded-xl bg-white/75 p-3 text-[#382A32]">
                    <div className="text-[11px] opacity-75">GMV Share</div>
                    <div className="text-lg font-bold">{seg.revShare}</div>
                  </div>
                  <div className="rounded-xl bg-white/75 p-3 text-[#382A32]">
                    <div className="text-[11px] opacity-75">Typical Cadence</div>
                    <div className="text-lg font-bold">{seg.cadence}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Customer Journey Panorama */}
        <section className="mt-14 space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <span className="text-xs font-bold uppercase tracking-widest text-[var(--text-secondary)]">End-to-End Lifecycle</span>
              <h2 className="font-editorial text-2xl font-bold">From first product view to repeat loyalty</h2>
            </div>
            <Link href="/workspace/customers/journey" className="text-xs font-bold text-[#C4481B] hover:underline">
              Inspect Funnels &amp; Sankey →
            </Link>
          </div>
          <div className="rona-card rounded-3xl p-5">
            <JourneyPanoramaSvg />
          </div>
        </section>

        {/* Editorial Capability Index */}
        <section className="mt-14 space-y-5">
          <div>
            <span className="text-xs font-bold uppercase tracking-widest text-[var(--text-secondary)]">Platform Capabilities</span>
            <h2 className="font-editorial text-2xl font-bold sm:text-3xl">Six analytical engines in one modular monolith</h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {capabilities.map((cap) => (
              <Link
                key={cap.no}
                href={cap.href}
                className="rona-card group flex flex-col justify-between rounded-2xl p-5 transition-colors hover:border-[#F47748]"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono-num text-xs font-bold text-[var(--text-secondary)]">{cap.no}</span>
                    <span
                      className="rounded-full px-2.5 py-0.5 text-[11px] font-bold"
                      style={{ backgroundColor: cap.bg, color: cap.ink }}
                    >
                      {cap.tag}
                    </span>
                  </div>
                  <h3 className="mt-3 text-base font-bold group-hover:text-[#C4481B] dark:group-hover:text-[#FF9A73]">
                    {cap.title}
                  </h3>
                  <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{cap.desc}</p>
                </div>
                <div className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-[var(--text-primary)]">
                  <span>Open module</span>
                  <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Dataset & Scientific Integrity Ledger (Zero Fake Testimonials) */}
        <section id="datasets-ledger" className="mt-14 rona-card rounded-3xl p-6 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <span className="text-xs font-bold uppercase tracking-widest text-[var(--pastel-mint-ink)]">
                Dataset &amp; Methodology Transparency
              </span>
              <h2 className="font-editorial mt-1 text-2xl font-bold">
                Verified empirical benchmarks &amp; strict provenance separation
              </h2>
            </div>
            <Link
              href="/workspace/data/quality"
              className="rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 text-xs font-semibold hover:bg-[var(--bg-secondary)]"
            >
              Inspect Data Quality Suite →
            </Link>
          </div>

          <div className="mt-6 grid gap-3 md:grid-cols-2">
            {[
              { title: "No Future Leakage", desc: "Churn & CLV features strictly lock at T_cutoff; evaluation occurs strictly on (T_cutoff, T_cutoff + H]. Recommendation evaluation holds out each buyer's latest order." },
              { title: "GMV != Platform Revenue", desc: "Empirical marketplace & giftware datasets without COGS or take-rate tables display GMV & Net Merchandise Value while marking platform revenue & margins as Unavailable in Source." },
              { title: "Immature Cohort Honesty", desc: "Acquisition cohort heatmaps label unelapsed future months as Immature (null) rather than misleadingly displaying 0.0% retention." },
              { title: "Experimental vs Observational", desc: "Uplift modeling (S/T/X/AIPW) runs exclusively on randomized treatment assignments (Criteo Uplift & Synthetic Studio) — never fabricated from purchase logs." },
            ].map((rule) => (
              <div key={rule.title} className="rona-surface-alt flex items-start gap-3 rounded-2xl p-4">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#C4481B]" />
                <div>
                  <h3 className="text-sm font-bold">{rule.title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">{rule.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="mt-16 border-t border-[var(--border-hairline)] bg-[var(--bg-secondary)] py-8">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-[var(--text-secondary)] sm:px-8">
          <div className="flex items-center gap-3">
            <img src="/brand/logo-mark.svg" alt="RONA" className="h-6 w-6" />
            <span>
              <strong className="text-[var(--text-primary)]">RONA</strong> — Customer &amp; Commerce Intelligence Platform · Open-Source Portfolio
            </span>
          </div>
          <div className="flex items-center gap-4">
            <Link href="/workspace" className="hover:underline">Workspace</Link>
            <Link href="/workspace/data/sql" className="hover:underline">SQL Workspace</Link>
            <Link href="/workspace/system/docs" className="hover:underline">Methodology</Link>
            <Link href="/workspace/system/reports" className="hover:underline">Reports</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
