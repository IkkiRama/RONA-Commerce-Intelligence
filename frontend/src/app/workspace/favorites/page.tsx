"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Trash2 } from "lucide-react";
import { apiDelete, apiGet, apiPost } from "@/lib/api";

export default function FavoritesPage() {
  const [items, setItems] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [note, setNote] = useState("");

  const load = () => {
    apiGet<{ favorites: any[] }>("/api/v1/favorites").then((r) => setItems(r.favorites || [])).catch(() => setItems([]));
  };

  useEffect(() => {
    load();
  }, []);

  const addNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await apiPost("/api/v1/favorites", { item_type: "analyst_note", title, route: "/workspace", note });
    setTitle("");
    setNote("");
    load();
  };

  const remove = async (id: string) => {
    await apiDelete(`/api/v1/favorites/${id}`);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="rona-card rounded-2xl p-5">
        <h1 className="font-editorial text-2xl font-bold">Favorites, Bookmarks &amp; Analyst Notes</h1>
        <p className="text-xs text-[var(--text-secondary)]">Persisted inside DuckDB (`workspace_favorites`) across sessions.</p>

        <form onSubmit={addNote} className="mt-4 grid gap-3 sm:grid-cols-3">
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Bookmark title..." className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2 text-xs" />
          <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Analytical observation..." className="rounded-xl border border-[var(--border-hairline)] bg-[var(--bg-secondary)] px-3 py-2 text-xs" />
          <button type="submit" className="rounded-xl bg-[#382A32] px-4 py-2 text-xs font-bold text-[#FFF9F1] dark:bg-[#F47748] dark:text-[#20191E]">Save Note</button>
        </form>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {items.length === 0 ? (
          <div className="rona-card rounded-2xl p-6 text-xs text-[var(--text-secondary)]">No saved favorites yet. Pin an overview snapshot or create an analyst note above.</div>
        ) : (
          items.map((f) => (
            <div key={f.favorite_id} className="rona-card flex items-start justify-between gap-3 rounded-2xl p-4">
              <div className="space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-[#C4481B]">{f.item_type}</span>
                <h3 className="text-sm font-bold">{f.title}</h3>
                {f.note && <p className="text-xs text-[var(--text-secondary)]">{f.note}</p>}
                <Link href={f.route || "/workspace"} className="inline-block text-xs font-semibold underline">Open view →</Link>
              </div>
              <button type="button" onClick={() => remove(f.favorite_id)} className="rounded p-1.5 text-red-600 hover:bg-[var(--bg-secondary)]" aria-label="Delete favorite">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
