"use client";

import React, { useEffect, useState } from "react";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function PaymentsPricingPage() {
  const { datasetId } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/payments-pricing?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  if (!env) return <div className="rona-card rounded-2xl p-6 text-sm text-[var(--text-secondary)]">Loading payment mix &amp; pricing analytics...</div>;
  const d = env.data;

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Payments & Pricing Intelligence"
        subtitle="Payment instrument distribution, installment depth, and observational price-demand diagnostics."
        moduleColor="var(--pastel-pool)"
      />

      {d.payments?.length > 0 ? (
        <EChartBox
          title="Payment Method Total Value"
          tableRows={d.payments}
          option={{
            xAxis: { type: "category", data: d.payments.map((p: any) => p.payment_type) },
            yAxis: { type: "value" },
            series: [{ name: "Payment Total", type: "bar", data: d.payments.map((p: any) => p.total_value), itemStyle: { color: "#FFE39A", borderColor: "#5C4305", borderWidth: 1 } }],
          }}
        />
      ) : (
        <div className="rona-card rounded-2xl p-4 text-xs text-[var(--text-secondary)]">Detailed payment instrument splits are not present in this dataset (switch to Olist Brazil or Synthetic Commerce Studio).</div>
      )}

      {d.pricing && (
        <div className="rona-card rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-bold">Cross-Sectional Price Distribution &amp; Observational Slope</h2>
          <div className="grid gap-4 sm:grid-cols-3 font-mono-num">
            <div className="rona-surface-alt rounded-xl p-3">
              <div className="font-sans text-[11px] text-[var(--text-secondary)]">Median SKU Price</div>
              <div className="mt-1 text-lg font-bold">{formatMoney(d.pricing.median_price, env.currency)}</div>
            </div>
            <div className="rona-surface-alt rounded-xl p-3">
              <div className="font-sans text-[11px] text-[var(--text-secondary)]">90th Percentile Price</div>
              <div className="mt-1 text-lg font-bold">{formatMoney(d.pricing.p90_price, env.currency)}</div>
            </div>
            <div className="rona-surface-alt rounded-xl p-3">
              <div className="font-sans text-[11px] text-[var(--text-secondary)]">Log-Log Price-Units Slope</div>
              <div className="mt-1 text-lg font-bold">{d.pricing.observational_log_log_slope}</div>
            </div>
          </div>
          <p className="text-xs text-[var(--text-secondary)]">{d.pricing.caveat}</p>
        </div>
      )}
    </div>
  );
}
