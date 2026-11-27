"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  BookOpen,
  Boxes,
  Compass,
  Database,
  FileText,
  FlaskConical,
  GitBranch,
  Globe,
  Heart,
  History,
  Layers,
  LayoutDashboard,
  LineChart,
  MapPin,
  Menu,
  MessageSquareText,
  Moon,
  Network,
  PackageCheck,
  RefreshCw,
  Scale,
  Search,
  Settings,
  Share2,
  ShieldAlert,
  Sliders,
  Sparkles,
  Store,
  Sun,
  Tag,
  Terminal,
  TrendingUp,
  Truck,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { ProvenanceBadge } from "@/components/ProvenanceBanner";
import { apiGet } from "@/lib/api";
import { tr } from "@/lib/i18n";

interface NavItem {
  href: string;
  labelKey: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  groupKey: string;
  accent: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    groupKey: "nav_workspace",
    accent: "var(--pastel-butter)",
    items: [
      { href: "/workspace", labelKey: "nav_overview", icon: LayoutDashboard },
      { href: "/workspace/sales", labelKey: "nav_sales", icon: TrendingUp },
      { href: "/workspace/products", labelKey: "nav_products", icon: Boxes },
      { href: "/workspace/custom", labelKey: "nav_custom", icon: Sliders },
      { href: "/workspace/favorites", labelKey: "nav_favorites", icon: Heart },
    ],
  },
  {
    groupKey: "nav_customers",
    accent: "var(--pastel-peach)",
    items: [
      { href: "/workspace/customers/360", labelKey: "nav_c360", icon: Users },
      { href: "/workspace/customers/segments", labelKey: "nav_segments", icon: Compass },
      { href: "/workspace/customers/cohorts", labelKey: "nav_cohorts", icon: Layers },
      { href: "/workspace/customers/churn", labelKey: "nav_churn", icon: Activity },
      { href: "/workspace/customers/clv", labelKey: "nav_clv", icon: Wallet },
      { href: "/workspace/customers/journey", labelKey: "nav_journey", icon: GitBranch },
    ],
  },
  {
    groupKey: "nav_recommendations",
    accent: "var(--pastel-mint)",
    items: [
      { href: "/workspace/recommendations/lab", labelKey: "nav_rec_lab", icon: Sparkles },
      { href: "/workspace/recommendations/basket", labelKey: "nav_basket", icon: Network },
      { href: "/workspace/recommendations/affinity", labelKey: "nav_affinity", icon: GitBranch },
      { href: "/workspace/recommendations/next-purchase", labelKey: "nav_next_purchase", icon: PackageCheck },
    ],
  },
  {
    groupKey: "nav_growth",
    accent: "var(--pastel-blush)",
    items: [
      { href: "/workspace/growth/campaigns", labelKey: "nav_campaigns", icon: BarChart3 },
      { href: "/workspace/growth/audiences", labelKey: "nav_audiences", icon: Users },
      { href: "/workspace/growth/ab-testing", labelKey: "nav_ab", icon: FlaskConical },
      { href: "/workspace/growth/uplift", labelKey: "nav_uplift", icon: Scale },
      { href: "/workspace/growth/promotions", labelKey: "nav_promotions", icon: TrendingUp },
      { href: "/workspace/growth/simulator", labelKey: "nav_simulator", icon: Sliders },
    ],
  },
  {
    groupKey: "nav_operations",
    accent: "var(--pastel-pool)",
    items: [
      { href: "/workspace/ops/forecasting", labelKey: "nav_forecasting", icon: LineChart },
      { href: "/workspace/ops/inventory", labelKey: "nav_inventory", icon: Boxes },
      { href: "/workspace/ops/delivery", labelKey: "nav_delivery", icon: Truck },
      { href: "/workspace/ops/sellers", labelKey: "nav_sellers", icon: Store },
      { href: "/workspace/ops/geography", labelKey: "nav_geography", icon: MapPin },
      { href: "/workspace/ops/payments", labelKey: "nav_payments", icon: Wallet },
      { href: "/workspace/ops/pricing", labelKey: "nav_pricing", icon: Tag },
      { href: "/workspace/ops/anomalies", labelKey: "nav_anomalies", icon: ShieldAlert },
      { href: "/workspace/ops/reviews", labelKey: "nav_reviews", icon: MessageSquareText },
    ],
  },
  {
    groupKey: "nav_data_models",
    accent: "var(--pastel-lavender)",
    items: [
      { href: "/workspace/data/explorer", labelKey: "nav_explorer", icon: Database },
      { href: "/workspace/data/sql", labelKey: "nav_sql", icon: Terminal },
      { href: "/workspace/data/schema", labelKey: "nav_schema", icon: Network },
      { href: "/workspace/data/features", labelKey: "nav_features", icon: Layers },
      { href: "/workspace/data/models", labelKey: "nav_models", icon: Activity },
      { href: "/workspace/data/performance", labelKey: "nav_model_perf", icon: BarChart3 },
      { href: "/workspace/data/synthetic", labelKey: "nav_synthetic", icon: Sparkles },
    ],
  },
  {
    groupKey: "nav_system",
    accent: "var(--bg-secondary)",
    items: [
      { href: "/workspace/system/reports", labelKey: "nav_reports", icon: FileText },
      { href: "/workspace/system/sync", labelKey: "nav_sync", icon: RefreshCw },
      { href: "/workspace/system/api", labelKey: "nav_api", icon: Globe },
      { href: "/workspace/system/quality", labelKey: "nav_quality", icon: ShieldAlert },
      { href: "/workspace/system/docs", labelKey: "nav_docs", icon: BookOpen },
      { href: "/workspace/system/settings", labelKey: "nav_settings", icon: Settings },
      { href: "/workspace/system/changelog", labelKey: "nav_changelog", icon: History },
    ],
  },
];

export function WorkspaceShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    datasetId,
    setDatasetId,
    datasets,
    activeDataset,
    lang,
    setLang,
    resolvedDark,
    setTheme,
    density,
    setDensity,
  } = useRona();

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [searchQ, setSearchQ] = useState("");
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [alerts, setAlerts] = useState<{ severity: string; module: string; message: string }[]>([]);
  const [copiedLink, setCopiedLink] = useState(false);

  useEffect(() => {
    apiGet<{ alerts: { severity: string; module: string; message: string }[] }>(`/api/v1/system/alerts?dataset_id=${encodeURIComponent(datasetId)}`)
      .then((r) => setAlerts(r.alerts || []))
      .catch(() => setAlerts([]));
  }, [datasetId]);

  const copyShareUrl = async () => {
    const url = `${window.location.origin}${pathname}?dataset=${encodeURIComponent(datasetId)}`;
    try {
      await navigator.clipboard.writeText(url);
      setCopiedLink(true);
      setTimeout(() => setCopiedLink(false), 2000);
    } catch {
      /* ignore clipboard denial */
    }
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
      if (e.key === "Escape") {
        setPaletteOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const flatRoutes = useMemo(() => {
    return NAV_GROUPS.flatMap((g) =>
      g.items.map((it) => ({
        ...it,
        group: tr(lang, g.groupKey),
        label: tr(lang, it.labelKey),
      }))
    );
  }, [lang]);

  const filteredRoutes = useMemo(() => {
    const q = searchQ.trim().toLowerCase();
    if (!q) return flatRoutes;
    return flatRoutes.filter(
      (r) => r.label.toLowerCase().includes(q) || r.group.toLowerCase().includes(q) || r.href.includes(q)
    );
  }, [flatRoutes, searchQ]);

  const readyDatasets = datasets.filter((d) => d.status === "ready");

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Skip to content link */}
      <a
        href="#rona-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#C4481B] focus:px-3 focus:py-2 focus:text-xs focus:font-bold focus:text-white"
      >
        Skip to analytical workspace
      </a>

      {/* Left 7-Group Navigation Sidebar */}
      <aside
        className={`${
          sidebarOpen ? "w-64" : "w-16"
        } sticky top-0 hidden h-screen shrink-0 flex-col border-r border-[var(--border-hairline)] bg-[var(--bg-surface)] transition-all duration-150 lg:flex`}
      >
        <div className="flex h-14 items-center justify-between border-b border-[var(--border-hairline)] px-3">
          <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
            <img src="/brand/logo-mark.svg" alt="RONA" className="h-8 w-8 shrink-0" />
            {sidebarOpen && (
              <span className="font-editorial text-lg font-bold tracking-tight">RONA</span>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen((s) => !s)}
            className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
            aria-label="Toggle sidebar"
          >
            <Menu className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
          {NAV_GROUPS.map((grp) => (
            <div key={grp.groupKey}>
              {sidebarOpen && (
                <div className="mb-1.5 flex items-center gap-2 px-2 text-[10px] font-bold uppercase tracking-widest text-[var(--text-secondary)]">
                  <span
                    className="h-2 w-2 rounded-full border border-[var(--border-hairline)]"
                    style={{ backgroundColor: grp.accent }}
                  />
                  <span>{tr(lang, grp.groupKey)}</span>
                </div>
              )}
              <ul className="space-y-0.5">
                {grp.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href;
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        title={tr(lang, item.labelKey)}
                        className={`flex items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-xs font-medium transition-colors ${
                          active
                            ? "bg-[#382A32] font-semibold text-[#FFF9F1] dark:bg-[#F47748] dark:text-[#20191E]"
                            : "text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)] hover:text-[var(--text-primary)]"
                        }`}
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        {sidebarOpen && <span className="truncate">{tr(lang, item.labelKey)}</span>}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Compact Workspace Topbar */}
        <header className="sticky top-0 z-20 flex h-14 flex-wrap items-center justify-between gap-2 border-b border-[var(--border-hairline)] bg-[var(--bg-surface)]/95 px-4 backdrop-blur-sm">
          <div className="flex items-center gap-2.5">
            <Link href="/" className="lg:hidden">
              <img src="/brand/logo-mark.svg" alt="RONA" className="h-7 w-7" />
            </Link>

            {/* Dataset Switcher */}
            <label htmlFor="rona-ds-switch" className="sr-only">
              Active Dataset
            </label>
            <select
              id="rona-ds-switch"
              value={datasetId}
              onChange={(e) => setDatasetId(e.target.value)}
              className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)]"
            >
              {(readyDatasets.length > 0 ? readyDatasets : [
                { dataset_id: "uci_retail_ii", name: "UCI Online Retail II" },
                { dataset_id: "olist_brazil", name: "Olist Brazilian E-Commerce" },
                { dataset_id: "synthetic_commerce", name: "RONA Synthetic Commerce Studio" },
              ]).map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.name}
                </option>
              ))}
            </select>

            {activeDataset && (
              <div className="hidden items-center gap-2 sm:flex">
                <ProvenanceBadge mode={activeDataset.provenance_mode} />
                {activeDataset.min_date && (
                  <span className="font-mono-num text-[11px] text-[var(--text-secondary)]">
                    {activeDataset.min_date} → {activeDataset.max_date}
                  </span>
                )}
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Jump to module...</span>
              <kbd className="rounded border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-1.5 py-0.5 font-mono-num text-[10px]">
                Ctrl+K
              </kbd>
            </button>

            <button
              type="button"
              onClick={copyShareUrl}
              className="hidden items-center gap-1 rounded-xl border border-[var(--border-hairline)] px-2.5 py-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)] sm:inline-flex"
              title="Copy shareable dataset link"
            >
              <Share2 className="h-3.5 w-3.5" />
              <span>{copiedLink ? "Copied" : "Share"}</span>
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setAlertsOpen((v) => !v)}
                className="relative rounded-xl border border-[var(--border-hairline)] p-1.5 hover:bg-[var(--bg-secondary)]"
                aria-label="Data alerts"
              >
                <Bell className="h-4 w-4" />
                {alerts.length > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-[#F47748] text-[10px] font-bold text-white">
                    {alerts.length}
                  </span>
                )}
              </button>
              {alertsOpen && (
                <div className="rona-card absolute right-0 mt-2 w-80 rounded-2xl p-3 shadow-xl z-40">
                  <div className="mb-2 flex items-center justify-between text-xs font-bold">
                    <span>Warehouse Alerts ({datasetId})</span>
                    <button type="button" onClick={() => setAlertsOpen(false)} className="text-[var(--text-secondary)]">Close</button>
                  </div>
                  {alerts.length === 0 ? (
                    <div className="text-xs text-[var(--text-secondary)]">No active threshold alerts on this dataset.</div>
                  ) : (
                    <ul className="space-y-1.5 text-xs">
                      {alerts.map((a, idx) => (
                        <li key={idx} className="rona-surface-alt rounded-xl p-2">
                          <div className="font-bold text-[#C4481B]">{a.module}</div>
                          <div className="text-[var(--text-secondary)]">{a.message}</div>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setDensity(density === "comfortable" ? "compact" : "comfortable")}
              className="hidden rounded-xl border border-[var(--border-hairline)] px-2.5 py-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)] md:inline-flex"
              title="Toggle density"
            >
              {density === "compact" ? "Compact" : "Comfy"}
            </button>

            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "id" : "en")}
              className="rounded-xl border border-[var(--border-hairline)] px-2.5 py-1.5 text-xs font-bold hover:bg-[var(--bg-secondary)]"
            >
              {lang.toUpperCase()}
            </button>

            <button
              type="button"
              onClick={() => setTheme(resolvedDark ? "light" : "dark")}
              className="rounded-xl border border-[var(--border-hairline)] p-1.5 hover:bg-[var(--bg-secondary)]"
              aria-label="Toggle theme"
            >
              {resolvedDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main
          id="rona-main"
          className={`flex-1 ${density === "compact" ? "p-3 space-y-4" : "p-4 sm:p-6 space-y-6"}`}
        >
          {children}
        </main>
      </div>

      {/* Ctrl+K Command Palette */}
      {paletteOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/40 p-4 pt-20"
          role="dialog"
          aria-modal="true"
          aria-label="Command palette"
        >
          <div className="rona-card w-full max-w-xl overflow-hidden rounded-2xl shadow-2xl">
            <div className="flex items-center gap-2 border-b border-[var(--border-hairline)] px-4 py-3">
              <Search className="h-4 w-4 text-[var(--text-secondary)]" />
              <input
                autoFocus
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search RONA modules (e.g. Churn, Uplift, SQL, Delivery, Olist)..."
                className="w-full bg-transparent text-sm outline-none"
              />
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                className="rounded-lg p-1 hover:bg-[var(--bg-secondary)]"
                aria-label="Close palette"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="max-h-80 overflow-y-auto p-2">
              {filteredRoutes.map((r) => {
                const Icon = r.icon;
                return (
                  <button
                    key={r.href}
                    type="button"
                    onClick={() => {
                      router.push(r.href);
                      setPaletteOpen(false);
                    }}
                    className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-xs hover:bg-[var(--bg-secondary)]"
                  >
                    <span className="flex items-center gap-2.5 font-semibold">
                      <Icon className="h-4 w-4 text-[#F47748]" />
                      {r.label}
                    </span>
                    <span className="text-[11px] text-[var(--text-secondary)]">{r.group}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
