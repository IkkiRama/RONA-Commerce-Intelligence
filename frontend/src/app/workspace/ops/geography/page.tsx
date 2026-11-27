"use client";

import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { EChartBox } from "@/components/EChartBox";
import { ProvenanceBanner } from "@/components/ProvenanceBanner";
import { useRona } from "@/components/RonaContext";
import { apiGet, formatMoney, ProvenanceEnvelope } from "@/lib/api";

export default function GeographyPage() {
  const { datasetId, resolvedDark } = useRona();
  const [env, setEnv] = useState<ProvenanceEnvelope | null>(null);
  const mapNodeRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  useEffect(() => {
    apiGet<ProvenanceEnvelope>(`/api/v1/ops/geography?dataset_id=${encodeURIComponent(datasetId)}`)
      .then(setEnv)
      .catch(() => setEnv(null));
  }, [datasetId]);

  const geojson = env?.data?.geojson;
  const regions = env?.data?.regions || [];

  useEffect(() => {
    if (!mapNodeRef.current || !geojson || !geojson.features?.length) return;
    if (mapRef.current) {
      mapRef.current.remove();
      mapRef.current = null;
    }

    const firstCoord = geojson.features[0].geometry.coordinates as [number, number];
    const map = new maplibregl.Map({
      container: mapNodeRef.current,
      center: firstCoord,
      zoom: 3.4,
      style: {
        version: 8,
        sources: {
          "rona-geo": { type: "geojson", data: geojson },
        },
        layers: [
          {
            id: "bg",
            type: "background",
            paint: { "background-color": resolvedDark ? "#20191E" : "#F8EFE7" },
          },
          {
            id: "rona-points",
            type: "circle",
            source: "rona-geo",
            paint: {
              "circle-radius": ["interpolate", ["linear"], ["get", "orders"], 10, 7, 1000, 16, 20000, 32],
              "circle-color": "#F47748",
              "circle-opacity": 0.78,
              "circle-stroke-width": 2,
              "circle-stroke-color": resolvedDark ? "#F9EFE8" : "#382A32",
            },
          },
        ],
      },
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("click", "rona-points", (e) => {
      const f = e.features?.[0];
      if (!f || !f.properties) return;
      new maplibregl.Popup()
        .setLngLat((f.geometry as any).coordinates)
        .setHTML(
          `<div style="font-family:sans-serif;font-size:12px;color:#382A32;"><strong>${f.properties.state_or_country}</strong><br/>Orders: ${f.properties.orders}<br/>AOV: ${f.properties.aov}</div>`
        )
        .addTo(map);
    });
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [geojson, resolvedDark]);

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        envelope={env}
        title="Geographic Analytics (MapLibre & State Aggregation)"
        subtitle="Privacy-safe state/country centroid bubbles and regional sales rankings."
        moduleColor="var(--pastel-pool)"
      />

      {geojson?.features?.length > 0 ? (
        <div className="rona-card overflow-hidden rounded-2xl p-4">
          <h2 className="mb-2 text-sm font-bold">Interactive MapLibre GL Regional Bubble Map (Click Markers for Details)</h2>
          <div ref={mapNodeRef} className="h-[360px] w-full rounded-xl border border-[var(--border-hairline)]" />
        </div>
      ) : (
        <div className="rona-card rounded-2xl p-4 text-xs text-[var(--text-secondary)]">
          State coordinates unavailable on this dataset; displaying country-level tabular breakdown below. Switch to Olist Brazil or Synthetic Studio for interactive MapLibre spatial coordinates.
        </div>
      )}

      <EChartBox
        title="Top Regions by Net Merchandise Sales"
        tableRows={regions}
        exportName={`${datasetId}_geography`}
        option={{
          xAxis: { type: "value" },
          yAxis: { type: "category", data: [...regions].slice(0, 15).reverse().map((r: any) => r.state_or_country) },
          series: [{ name: "Net Sales", type: "bar", data: [...regions].slice(0, 15).reverse().map((r: any) => r.net_sales), itemStyle: { color: "#BCE2F3", borderColor: "#124863", borderWidth: 1 } }],
        }}
      />

      <div className="rona-card rounded-2xl p-5 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">State / Country</th>
              <th className="px-3 py-2">Region</th>
              <th className="px-3 py-2">Orders</th>
              <th className="px-3 py-2">Identified Buyers</th>
              <th className="px-3 py-2">Net Sales</th>
              <th className="px-3 py-2">AOV</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
            {regions.map((r: any, idx: number) => (
              <tr key={idx}>
                <td className="px-3 py-2 font-sans font-semibold">{r.state_or_country}</td>
                <td className="px-3 py-2 font-sans">{r.region || r.country}</td>
                <td className="px-3 py-2">{r.orders}</td>
                <td className="px-3 py-2">{r.customers}</td>
                <td className="px-3 py-2">{formatMoney(r.net_sales, env?.currency)}</td>
                <td className="px-3 py-2">{formatMoney(r.aov, env?.currency)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
