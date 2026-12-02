export function downloadBlob(content: string, filename: string, mime: string): void {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function escapeCsvCell(val: unknown): string {
  const str = val === null || val === undefined ? "" : String(val);
  const safe = /^[=+\-@]/.test(str) ? `'${str}` : str;
  if (/[",\n\r]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}

export function exportRowsCsv(rows: Record<string, unknown>[], filename: string): void {
  if (!rows.length) return;
  const cols = Object.keys(rows[0]);
  const lines = [
    cols.map(escapeCsvCell).join(","),
    ...rows.map((r) => cols.map((c) => escapeCsvCell(r[c])).join(",")),
  ];
  downloadBlob("\uFEFF" + lines.join("\n"), filename, "text/csv;charset=utf-8;");
}

export function exportJson(payload: unknown, filename: string): void {
  downloadBlob(JSON.stringify(payload, null, 2), filename, "application/json");
}

export function rowsToLatexTable(
  rows: Record<string, unknown>[],
  caption = "RONA Analytical Export"
): string {
  if (!rows.length) return "% Empty table";
  const cols = Object.keys(rows[0]);
  const header = cols.map((c) => c.replace(/_/g, "\\_")).join(" & ") + " \\\\";
  const body = rows
    .slice(0, 30)
    .map((r) => cols.map((c) => String(r[c] ?? "").replace(/_/g, "\\_")).join(" & ") + " \\\\")
    .join("\n");
  return [
    "\\begin{table}[ht]",
    "\\centering",
    `\\caption{${caption}}`,
    `\\begin{tabular}{${"l".repeat(cols.length)}}`,
    "\\hline",
    header,
    "\\hline",
    body,
    "\\hline",
    "\\end{tabular}",
    "\\end{table}",
  ].join("\n");
}
