import { describe, expect, it } from "vitest";
import { formatMoney, formatNum } from "@/lib/api";
import { escapeCsvCell, rowsToLatexTable } from "@/lib/export";
import { DICTIONARY, tr } from "@/lib/i18n";
import { NAV_GROUPS } from "@/components/WorkspaceShell";

describe("RONA Frontend Utilities & Navigation", () => {
  it("supports bilingual EN and ID translations", () => {
    expect(tr("en", "brand_philosophy")).toBe("Every Customer Has a Story");
    expect(tr("id", "brand_philosophy")).toBe("Setiap Pelanggan Punya Cerita");
    expect(tr("id", "unavailable_source")).toBe("Tidak Tersedia di Sumber");
  });

  it("provides complete EN and ID translations for every navigation group and route", () => {
    for (const grp of NAV_GROUPS) {
      expect(DICTIONARY.en[grp.groupKey]).toBeTruthy();
      expect(DICTIONARY.id[grp.groupKey]).toBeTruthy();
      for (const item of grp.items) {
        expect(DICTIONARY.en[item.labelKey]).toBeTruthy();
        expect(DICTIONARY.id[item.labelKey]).toBeTruthy();
      }
    }
  });

  it("formats currencies and tabular numbers accurately", () => {
    expect(formatMoney(1234.5, "USD")).toContain("1,234.5");
    expect(formatMoney(null, "USD")).toBe("—");
    expect(formatNum(99441)).toBe("99,441");
  });

  it("neutralizes CSV spreadsheet formula injection characters", () => {
    expect(escapeCsvCell("=SUM(A1:A2)")).toBe("'=SUM(A1:A2)");
    expect(escapeCsvCell("@evil")).toBe("'@evil");
    expect(escapeCsvCell('=1+1, "quote"')).toBe('"\'=1+1, ""quote"""');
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
    expect(totalRoutes).toBeGreaterThanOrEqual(37);
  });
});
