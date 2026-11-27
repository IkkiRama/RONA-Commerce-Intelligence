"use client";

import React from "react";
import { AlertTriangle, Database, FlaskConical, Info, Sparkles } from "lucide-react";
import { ProvenanceEnvelope, ProvenanceMode } from "@/lib/api";
import { useRona } from "@/components/RonaContext";
import { tr } from "@/lib/i18n";

const BADGE_STYLE: Record<ProvenanceMode, { bg: string; fg: string; border: string }> = {
  empirical: { bg: "var(--pastel-mint)", fg: "var(--pastel-mint-ink)", border: "#8CD7B2" },
  synthetic: { bg: "var(--pastel-lavender)", fg: "var(--pastel-lavender-ink)", border: "#BFA2F2" },
  simulated: { bg: "var(--pastel-butter)", fg: "var(--pastel-butter-ink)", border: "#E5C158" },
  experimental: { bg: "var(--pastel-pool)", fg: "var(--pastel-pool-ink)", border: "#87C7E3" },
  stale: { bg: "var(--pastel-peach)", fg: "var(--pastel-peach-ink)", border: "#E8A688" },
  unavailable: { bg: "var(--pastel-blush)", fg: "var(--pastel-blush-ink)", border: "#E295B5" },
};

export function ProvenanceBadge({ mode }: { mode: ProvenanceMode }) {
  const { lang } = useRona();
  const s = BADGE_STYLE[mode] || BADGE_STYLE.empirical;
  const labelKey = `provenance_${mode}`;
  const label = tr(lang, labelKey) === labelKey ? mode.toUpperCase() : tr(lang, labelKey);

  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold tracking-wider"
      style={{ backgroundColor: s.bg, color: s.fg, borderColor: s.border }}
    >
      {mode === "synthetic" || mode === "simulated" ? (
        <Sparkles className="h-3 w-3" aria-hidden="true" />
      ) : mode === "experimental" ? (
        <FlaskConical className="h-3 w-3" aria-hidden="true" />
      ) : (
        <Database className="h-3 w-3" aria-hidden="true" />
      )}
      {label}
    </span>
  );
}

export function ProvenanceBanner({
  envelope,
  title,
  subtitle,
  moduleColor = "var(--pastel-peach)",
}: {
  envelope: ProvenanceEnvelope | null;
  title: string;
  subtitle?: string;
  moduleColor?: string;
}) {
  return (
    <div className="rona-card rounded-2xl p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <span
              className="inline-block h-3 w-3 rounded-sm border border-[var(--border-hairline)]"
              style={{ backgroundColor: moduleColor }}
              aria-hidden="true"
            />
            <h1 className="font-editorial text-2xl font-semibold tracking-tight">{title}</h1>
            {envelope && <ProvenanceBadge mode={envelope.provenance_mode} />}
          </div>
          {subtitle && (
            <p className="text-sm text-[var(--text-secondary)]">{subtitle}</p>
          )}
        </div>

        {envelope && (
          <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--text-secondary)] font-mono-num">
            <span>
              Source: <strong className="text-[var(--text-primary)]">{envelope.dataset_name}</strong>
            </span>
            {envelope.date_range?.min_date && (
              <span>
                Window: <strong className="text-[var(--text-primary)]">{envelope.date_range.min_date} → {envelope.date_range.max_date}</strong>
              </span>
            )}
            <span>
              Grain: <strong className="text-[var(--text-primary)]">{envelope.analytical_grain}</strong>
            </span>
            <span>
              n = <strong className="text-[var(--text-primary)]">{envelope.sample_size.toLocaleString()}</strong>
            </span>
          </div>
        )}
      </div>

      {envelope?.methodology_note && (
        <div className="mt-3 flex items-start gap-2 rounded-xl bg-[var(--bg-secondary)] px-3 py-2 text-xs text-[var(--text-secondary)]">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--brand-tangerine-ink)]" aria-hidden="true" />
          <span>{envelope.methodology_note}</span>
        </div>
      )}

      {envelope?.warnings && envelope.warnings.length > 0 && (
        <div className="mt-2 space-y-1">
          {envelope.warnings.map((w, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2 rounded-xl border border-[#E5C158] bg-[var(--pastel-butter)] px-3 py-2 text-xs font-medium text-[var(--pastel-butter-ink)]"
            >
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
