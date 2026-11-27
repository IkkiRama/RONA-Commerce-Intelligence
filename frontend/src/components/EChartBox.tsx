"use client";

import React, { useEffect, useRef, useState } from "react";
import * as echarts from "echarts";
import { Download, Maximize2, Minimize2, Table as TableIcon, BarChart2 } from "lucide-react";
import { useRona } from "@/components/RonaContext";
import { exportRowsCsv } from "@/lib/export";

interface EChartBoxProps {
  title: string;
  subtitle?: string;
  option: echarts.EChartsOption;
  height?: number;
  tableRows?: Record<string, unknown>[];
  exportName?: string;
}

export function EChartBox({
  title,
  subtitle,
  option,
  height = 320,
  tableRows,
  exportName = "rona_chart",
}: EChartBoxProps) {
  const { resolvedDark } = useRona();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const [showTable, setShowTable] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (showTable || !containerRef.current) return;
    if (!chartRef.current) {
      chartRef.current = echarts.init(containerRef.current);
    }
    const textColor = resolvedDark ? "#CDBFC8" : "#67595C";
    const titleColor = resolvedDark ? "#F9EFE8" : "#382A32";
    const splitLineColor = resolvedDark ? "#503E49" : "#EADFD6";

    const themedOption: echarts.EChartsOption = {
      backgroundColor: "transparent",
      textStyle: { fontFamily: "Manrope, system-ui, sans-serif", color: textColor },
      tooltip: {
        trigger: "axis",
        backgroundColor: resolvedDark ? "#2C232A" : "#FFFFFF",
        borderColor: splitLineColor,
        textStyle: { color: titleColor, fontSize: 12 },
        ...(typeof option.tooltip === "object" ? option.tooltip : {}),
      },
      grid: { left: 52, right: 24, top: 56, bottom: 36, containLabel: true, ...(typeof option.grid === "object" ? option.grid : {}) },
      ...option,
      ...(option.legend
        ? {
            legend: {
              ...(typeof option.legend === "object" && !Array.isArray(option.legend) ? option.legend : {}),
              textStyle: {
                color: textColor,
                ...(typeof option.legend === "object" && !Array.isArray(option.legend) ? option.legend.textStyle : {}),
              },
            },
          }
        : {}),
    };
    chartRef.current.setOption(themedOption, true);

    const handleResize = () => chartRef.current?.resize();
    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
    };
  }, [option, resolvedDark, showTable, expanded]);

  useEffect(() => {
    return () => {
      chartRef.current?.dispose();
      chartRef.current = null;
    };
  }, [showTable]);

  const handlePngDownload = () => {
    if (!chartRef.current) return;
    const url = chartRef.current.getDataURL({ type: "png", pixelRatio: 2, backgroundColor: resolvedDark ? "#2C232A" : "#FFFFFF" });
    const a = document.createElement("a");
    a.href = url;
    a.download = `${exportName}.png`;
    a.click();
  };

  const handleSvgDownload = () => {
    const tmp = document.createElement("div");
    tmp.style.width = "900px";
    tmp.style.height = "480px";
    const svgChart = echarts.init(tmp, undefined, { renderer: "svg", width: 900, height: 480 });
    svgChart.setOption({ backgroundColor: resolvedDark ? "#2C232A" : "#FFFFFF", ...option });
    const svgStr = svgChart.renderToSVGString();
    svgChart.dispose();
    const blob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${exportName}.svg`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const cols = tableRows && tableRows.length > 0 ? Object.keys(tableRows[0]) : [];

  return (
    <div
      className={`rona-card rounded-2xl p-4 ${expanded ? "fixed inset-4 z-50 flex flex-col overflow-auto shadow-2xl" : ""}`}
    >
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-[var(--text-primary)]">{title}</h3>
          {subtitle && <p className="text-xs text-[var(--text-secondary)]">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-1.5">
          {tableRows && tableRows.length > 0 && (
            <button
              type="button"
              onClick={() => setShowTable((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2 py-1 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
              title="Toggle accessible data table"
            >
              {showTable ? <BarChart2 className="h-3.5 w-3.5" /> : <TableIcon className="h-3.5 w-3.5" />}
              <span>{showTable ? "Chart" : "Table"}</span>
            </button>
          )}
          {tableRows && tableRows.length > 0 && (
            <button
              type="button"
              onClick={() => exportRowsCsv(tableRows, `${exportName}.csv`)}
              className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2 py-1 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
              title="Export CSV"
            >
              <Download className="h-3.5 w-3.5" />
              <span>CSV</span>
            </button>
          )}
          {!showTable && (
            <>
              <button
                type="button"
                onClick={handlePngDownload}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2 py-1 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
                title="Download PNG"
              >
                PNG
              </button>
              <button
                type="button"
                onClick={handleSvgDownload}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] px-2 py-1 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
                title="Download Vector SVG"
              >
                SVG
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => setExpanded((e) => !e)}
            className="rounded-lg border border-[var(--border-hairline)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)]"
            aria-label={expanded ? "Minimize chart" : "Expand chart"}
          >
            {expanded ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      {showTable && tableRows ? (
        <div className="max-h-80 overflow-auto rounded-xl border border-[var(--border-hairline)]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[var(--bg-secondary)] text-[var(--text-secondary)]">
              <tr>
                {cols.map((c) => (
                  <th key={c} className="px-3 py-2 font-semibold">{c}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-hairline)] font-mono-num">
              {tableRows.slice(0, 60).map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-[var(--bg-secondary)]/50">
                  {cols.map((c) => (
                    <td key={c} className="px-3 py-1.5 whitespace-nowrap">
                      {row[c] === null || row[c] === undefined ? "—" : String(row[c])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div
          ref={containerRef}
          style={{ height: expanded ? "75vh" : `${height}px`, width: "100%" }}
          role="img"
          aria-label={title}
        />
      )}
    </div>
  );
}
