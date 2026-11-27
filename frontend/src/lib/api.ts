export type ProvenanceMode =
  | "empirical"
  | "synthetic"
  | "simulated"
  | "experimental"
  | "stale"
  | "unavailable";

export interface ProvenanceEnvelope<T = any> {
  dataset_id: string;
  dataset_name: string;
  provenance_mode: ProvenanceMode;
  date_range: { min_date: string | null; max_date: string | null };
  analytical_grain: string;
  sample_size: number;
  currency: string | null;
  methodology_note: string;
  warnings: string[];
  generated_at: string;
  data: T;
}

export interface DatasetInfo {
  dataset_id: string;
  name: string;
  provenance_mode: ProvenanceMode;
  license: string;
  currency: string | null;
  min_date: string | null;
  max_date: string | null;
  supports_events: boolean;
  supports_uplift: boolean;
  supports_reviews: boolean;
  supports_delivery: boolean;
  supports_inventory: boolean;
  supports_margins: boolean;
  row_summary: Record<string, any>;
  status: string;
}

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

export async function apiGet<T = any>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function apiPost<T = any>(
  path: string,
  body: unknown,
  headers: Record<string, string> = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const parsed = await res.json();
      msg = parsed.detail || msg;
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function apiDelete<T = any>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export function formatMoney(
  val: number | null | undefined,
  currency: string | null | undefined = "USD"
): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  const cur = currency || "USD";
  const maxDigits = cur === "IDR" ? 0 : 2;
  try {
    return new Intl.NumberFormat(cur === "IDR" ? "id-ID" : "en-US", {
      style: "currency",
      currency: cur,
      maximumFractionDigits: maxDigits,
    }).format(val);
  } catch {
    return `${cur} ${val.toLocaleString()}`;
  }
}

export function formatNum(val: number | null | undefined, decimals = 0): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: decimals,
    minimumFractionDigits: decimals,
  }).format(val);
}
