"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiGet, DatasetInfo } from "@/lib/api";
import { Lang } from "@/lib/i18n";

export type ThemeMode = "light" | "dark" | "system";
export type DensityMode = "comfortable" | "compact";

interface RonaContextValue {
  datasetId: string;
  setDatasetId: (id: string) => void;
  datasets: DatasetInfo[];
  activeDataset: DatasetInfo | null;
  refreshDatasets: () => Promise<void>;
  lang: Lang;
  setLang: (l: Lang) => void;
  theme: ThemeMode;
  setTheme: (t: ThemeMode) => void;
  resolvedDark: boolean;
  density: DensityMode;
  setDensity: (d: DensityMode) => void;
  adminToken: string;
  setAdminToken: (t: string) => void;
}

const RonaContext = createContext<RonaContextValue | null>(null);
const useIsoLayoutEffect = typeof window !== "undefined" ? React.useLayoutEffect : React.useEffect;

export function RonaProvider({ children }: { children: React.ReactNode }) {
  const [datasetId, setDatasetIdState] = useState<string>("uci_retail_ii");
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [lang, setLangState] = useState<Lang>("en");
  const [theme, setThemeState] = useState<ThemeMode>("light");
  const [resolvedDark, setResolvedDark] = useState<boolean>(false);
  const [density, setDensityState] = useState<DensityMode>("comfortable");
  const [adminToken, setAdminTokenState] = useState<string>("");

  useIsoLayoutEffect(() => {
    const urlDs = new URLSearchParams(window.location.search).get("dataset");
    const savedDs = localStorage.getItem("rona_dataset_id");
    const savedLang = localStorage.getItem("rona_lang") as Lang | null;
    const savedTheme = localStorage.getItem("rona_theme") as ThemeMode | null;
    const savedDensity = localStorage.getItem("rona_density") as DensityMode | null;
    const savedToken = localStorage.getItem("rona_admin_token");
    if (urlDs) {
      setDatasetIdState(urlDs);
      localStorage.setItem("rona_dataset_id", urlDs);
    } else if (savedDs) {
      setDatasetIdState(savedDs);
    }
    if (savedLang === "en" || savedLang === "id") setLangState(savedLang);
    if (savedTheme === "light" || savedTheme === "dark" || savedTheme === "system") {
      setThemeState(savedTheme);
    }
    if (savedDensity === "comfortable" || savedDensity === "compact") {
      setDensityState(savedDensity);
    }
    if (savedToken) setAdminTokenState(savedToken);
  }, []);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = theme === "dark" || (theme === "system" && media.matches);
      setResolvedDark(dark);
      document.documentElement.classList.toggle("dark", dark);
    };
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [theme]);

  const refreshDatasets = useCallback(async () => {
    try {
      const res = await apiGet<{ status: string; datasets: DatasetInfo[] }>("/api/v1/health");
      const list = res.datasets || [];
      setDatasets(list);
      const ready = list.filter((d) => d.status === "ready");
      setDatasetIdState((curr) => {
        if (ready.some((d) => d.dataset_id === curr)) return curr;
        if (ready.some((d) => d.dataset_id === "uci_retail_ii")) return "uci_retail_ii";
        if (ready.some((d) => d.dataset_id === "olist_brazil")) return "olist_brazil";
        return ready[0]?.dataset_id || curr;
      });
    } catch {
      // Backend offline fallback preserves current selection
    }
  }, []);

  useEffect(() => {
    refreshDatasets();
  }, [refreshDatasets]);

  const setDatasetId = (id: string) => {
    setDatasetIdState(id);
    localStorage.setItem("rona_dataset_id", id);
  };
  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("rona_lang", l);
  };
  const setTheme = (t: ThemeMode) => {
    setThemeState(t);
    localStorage.setItem("rona_theme", t);
  };
  const setDensity = (d: DensityMode) => {
    setDensityState(d);
    localStorage.setItem("rona_density", d);
  };
  const setAdminToken = (t: string) => {
    setAdminTokenState(t);
    localStorage.setItem("rona_admin_token", t);
  };

  const activeDataset = datasets.find((d) => d.dataset_id === datasetId) || null;

  return (
    <RonaContext.Provider
      value={{
        datasetId,
        setDatasetId,
        datasets,
        activeDataset,
        refreshDatasets,
        lang,
        setLang,
        theme,
        setTheme,
        resolvedDark,
        density,
        setDensity,
        adminToken,
        setAdminToken,
      }}
    >
      {children}
    </RonaContext.Provider>
  );
}

export function useRona(): RonaContextValue {
  const ctx = useContext(RonaContext);
  if (!ctx) throw new Error("useRona must be used inside RonaProvider");
  return ctx;
}
