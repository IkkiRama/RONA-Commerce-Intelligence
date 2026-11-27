"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, ProvenanceEnvelope } from "@/lib/api";

export default function ReviewsNlpPage() {
  const { datasetId, setDatasetId } = useRona();
  const [keyword, setKeyword] = useState("");
  const [queryKw, setQueryKw] = useState("");
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const q = new URLSearchParams({ dataset_id: datasetId });
    if (queryKw) q.set("keyword", queryKw);
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/reviews?${q.toString()}`)
      .then(setEnv)
      .catch(() => setEnv(null))
      .finally(() => setLoading(false));
  }, [datasetId, queryKw]);

  const d = env?.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Customer Review & Multilingual NLP Intelligence"
        subtitle="TF-IDF + Balanced LogisticRegression sentiment classifier, NMF topic discovery, aspect breakdown & star-vs-text audit (PT / ID / EN)."
        moduleColor="var(--pastel-blush)"
      />

      {loading ? (
        <div className="rona-card rounded-2xl p-8 text-sm text-[var(--text-secondary)]">Vectorizing customer reviews &amp; extracting NMF topics...</div>
      ) : !d?.supported ? (
        <div className="rona-card rounded-2xl p-6 space-y-3">
          <p className="text-xs text-[var(--text-secondary)]">{env?.warnings?.[0] || "Written customer reviews unavailable on this source."}</p>
          <div className="flex gap-2">
            <button type="button" onClick={() => setDatasetId("olist_brazil")} className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">
              Switch to Olist Brazil (98,410 Portuguese Reviews)
            </button>
            <button type="button" onClick={() => setDatasetId("synthetic_commerce")} className="rounded-xl border border-[var(--border-hairline)] px-4 py-2 text-xs font-semibold">
              Switch to Synthetic Studio (ID/EN)
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3 font-mono-num">
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Weak-Supervision Macro-F1</div>
              <div className="mt-1 text-2xl font-bold">{d.classifier?.macro_f1}</div>
              <div className="font-sans text-[11px] text-[var(--text-secondary)]">{d.classifier?.model}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Languages Detected</div>
              <div className="mt-1 text-lg font-bold">{Object.entries(d.languages || {}).map(([k, v]) => `${k.toUpperCase()}: ${v}`).join(" · ")}</div>
            </div>
            <div className="rona-card rounded-2xl p-4">
              <div className="font-sans text-xs text-[var(--text-secondary)]">Star vs Text Discrepancies</div>
              <div className="mt-1 text-2xl font-bold text-[#C4481B]">{d.classifier?.star_text_discrepancies}</div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <EChartBox
              title="Aspect-Based Mention Volume & Negative Share %"
              tableRows={d.aspects}
              option={{
                legend: { data: ["Mentions", "Negative Share %"] },
                xAxis: { type: "category", data: (d.aspects || []).map((a: any) => a.aspect) },
                yAxis: [
                  { type: "value", name: "Mentions" },
                  { type: "value", name: "Neg %" },
                ],
                series: [
                  { name: "Mentions", type: "bar", data: (d.aspects || []).map((a: any) => a.mentions), itemStyle: { color: "#F7BED5", borderColor: "#7A1A42", borderWidth: 1 } },
                  { name: "Negative Share %", type: "line", yAxisIndex: 1, data: (d.aspects || []).map((a: any) => a.negative_share_pct), itemStyle: { color: "#C4481B" } },
                ],
              }}
            />

            <div className="rona-card rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-bold">Discovered NMF Review Topics</h3>
              <div className="space-y-2 text-xs">
                {(d.topics || []).map((t: any) => (
                  <div key={t.topic_id} className="rona-surface-alt rounded-xl p-3">
                    <div className="flex justify-between font-semibold">
                      <span>Topic #{t.topic_id}</span>
                      <span className="font-mono-num">{t.review_count} reviews · ★ {t.avg_rating}</span>
                    </div>
                    <div className="mt-1 font-mono-num text-[11px] text-[var(--text-secondary)]">{t.top_terms.join(" · ")}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="rona-card rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold">Search Customer Reviews</h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setQueryKw(keyword);
                }}
                className="flex gap-2 text-xs"
              >
                <input value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="Filter keyword (e.g. entrega, kurir)..." className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-1.5" />
                <button type="submit" className="rounded-xl bg-[#382A32] px-3 py-1.5 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">Search</button>
              </form>
            </div>
            <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
              {(d.reviews || []).map((r: any) => (
                <div key={r.review_id} className="rounded-xl border border-[var(--border-hairline)] p-3">
                  <div className="flex justify-between text-[11px] text-[var(--text-secondary)] font-mono-num">
                    <span>★ {r.rating}/5 · [{r.language_code.toUpperCase()}]</span>
                    <span>{r.review_date}</span>
                  </div>
                  <p className="mt-1">{r.review_text}</p>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
