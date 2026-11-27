"use client";

import React, { useState } from "react";
import { useRona } from "@/components/RonaContext";

export default function SettingsPage() {
  const { lang, setLang, theme, setTheme, density, setDensity, adminToken, setAdminToken } = useRona();
  const [tokenInput, setTokenInput] = useState(adminToken);
  const [saved, setSaved] = useState(false);

  const saveToken = (e: React.FormEvent) => {
    e.preventDefault();
    setAdminToken(tokenInput);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const resetAll = () => {
    localStorage.removeItem("rona_custom_widgets");
    setLang("en");
    setTheme("light");
    setDensity("comfortable");
    setAdminToken("");
    setTokenInput("");
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Workspace Preferences &amp; Admin Access</h1>
        <p className="text-xs text-[var(--text-secondary)]">Preferences persist locally; Admin token unlocks protected Data Sync, Model Promotion, and Connector Testing.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rona-card rounded-2xl p-5 space-y-4 text-xs">
          <h2 className="text-sm font-bold">Appearance &amp; Localization</h2>
          <div className="space-y-2">
            <div className="font-semibold">Language</div>
            <div className="flex gap-2">
              {(["en", "id"] as const).map((l) => (
                <button key={l} type="button" onClick={() => setLang(l)} className={`rounded-xl border px-3 py-1.5 font-semibold ${lang === l ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
                  {l === "en" ? "English (EN)" : "Bahasa Indonesia (ID)"}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <div className="font-semibold">Theme</div>
            <div className="flex gap-2">
              {(["light", "dark", "system"] as const).map((t) => (
                <button key={t} type="button" onClick={() => setTheme(t)} className={`rounded-xl border px-3 py-1.5 font-semibold capitalize ${theme === t ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
                  {t}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <div className="font-semibold">Table &amp; Card Density</div>
            <div className="flex gap-2">
              {(["comfortable", "compact"] as const).map((d) => (
                <button key={d} type="button" onClick={() => setDensity(d)} className={`rounded-xl border px-3 py-1.5 font-semibold capitalize ${density === d ? "bg-[#382A32] text-white dark:bg-[#F47748] dark:text-[#20191E]" : "border-[var(--border-hairline)]"}`}>
                  {d}
                </button>
              ))}
            </div>
          </div>

          <button type="button" onClick={resetAll} className="rounded-xl border border-[var(--border-hairline)] px-3 py-1.5 font-semibold hover:bg-[var(--bg-secondary)]">
            Reset Preferences to Defaults
          </button>
        </div>

        <form onSubmit={saveToken} className="rona-card rounded-2xl p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold">Protected Administrator Token</h2>
          <p className="text-[var(--text-secondary)]">Matches `RONA_ADMIN_TOKEN` on FastAPI backend (default local dev token in `.env.example`).</p>
          <input
            type="password"
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
            placeholder="Enter RONA admin token..."
            className="w-full rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2 font-mono-num"
          />
          <div className="flex items-center gap-3">
            <button type="submit" className="rounded-xl bg-[#382A32] px-4 py-2 font-bold text-white dark:bg-[#F47748] dark:text-[#20191E]">Save Admin Token</button>
            {saved && <span className="font-semibold text-[var(--pastel-mint-ink)]">Saved</span>}
          </div>
        </form>
      </div>
    </div>
  );
}
