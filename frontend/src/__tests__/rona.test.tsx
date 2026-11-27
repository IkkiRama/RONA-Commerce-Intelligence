import { describe, expect, it } from "vitest";
import { formatMoney, formatNum } from "@/lib/api";
import { rowsToLatexTable } from "@/lib/export";
import { tr } from "@/lib/i18n";
import { NAV_GROUPS } from "@/components/WorkspaceShell";

describe("RONA Frontend Utilities & Navigation", () => {
  it("supports bilingual EN and ID translations", () => {
    expect(tr("en", "brand_philosophy")).toBe("Every Customer Has a Story");
    expect(tr("id", "brand_philosophy")).toBe("Setiap Pelanggan Punya Cerita");
    expect(tr("id", "unavailable_source")).toBe("Tidak Tersedia di Sumber");
  });

  it("formats currencies and tabular numbers accurately", () => {
    expect(formatMoney(1234.5, "USD")).toContain("1,234.5");
    expect(formatMoney(null, "USD")).toBe("—");
    expect(formatNum(99441)).toBe("99,441");
  });

  it("exports valid LaTeX table markup", () => {
    const tex = rowsToLatexTable([{ model_name: "lgbm", roc_auc: 0.85 }], "Benchmark");
    expect(tex).toContain("\\begin{tabular}{ll}");
    expect(tex).toContain("model\\_name & roc\\_auc");
    expect(tex).toContain("lgbm & 0.85");
  });

  it("exposes all 7 navigation groups across the workspace", () => {
    expect(NAV_GROUPS.length).toBe(7);
    const totalRoutes = NAV_GROUPS.reduce((acc, g) => acc + g.items.length, 0);
    expect(totalRoutes).toBeGreaterThanOrEqual(33);
  });
});
