"use client";

import { useMemo, useState } from "react";

import { ApiError, listApps } from "@/lib/api";
import type { CatalogApp } from "@/lib/types";
import { AppLink, focusRing } from "./links";

/** Every app in the catalog, grouped by category — for people who'd rather browse than ask. */
export default function AppDirectory() {
  const [open, setOpen] = useState(false);
  const [apps, setApps] = useState<CatalogApp[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState("");

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && !apps) {
      setError(null);
      try {
        setApps(await listApps());
      } catch (e) {
        setError(e instanceof ApiError ? e.message : "Couldn't load the app list.");
      }
    }
  }

  const groups = useMemo(() => {
    const f = filter.trim().toLowerCase();
    const shown = (apps ?? []).filter(
      (a) => !f || a.name.toLowerCase().includes(f) || a.summary.toLowerCase().includes(f) || a.category.toLowerCase().includes(f),
    );
    const byCategory = new Map<string, CatalogApp[]>();
    for (const app of shown) byCategory.set(app.category, [...(byCategory.get(app.category) ?? []), app]);
    return [...byCategory.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([category, list]) => [category, list.sort((x, y) => x.name.localeCompare(y.name))] as const);
  }, [apps, filter]);

  return (
    <section className="mt-10">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-controls="app-directory"
        className={`flex w-full items-center justify-between rounded-xl border border-line bg-surface px-5 py-3.5 text-left font-medium hover:border-accent ${focusRing}`}
      >
        <span>Browse all One.IU apps</span>
        <span aria-hidden="true" className={`transition-transform ${open ? "rotate-180" : ""}`}>
          ▾
        </span>
      </button>

      {open && (
        <div id="app-directory" className="mt-4">
          {error && <p className="text-muted">{error}</p>}
          {!apps && !error && <p className="text-muted">Loading apps…</p>}
          {apps && (
            <>
              <label htmlFor="app-filter" className="sr-only">
                Filter apps
              </label>
              <input
                id="app-filter"
                type="search"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                placeholder={`Filter ${apps.length} apps`}
                className={`w-full rounded-lg border border-line bg-surface px-3.5 py-2.5 placeholder:text-muted ${focusRing}`}
              />
              {groups.length === 0 && <p className="mt-4 text-muted">No apps match &ldquo;{filter}&rdquo;.</p>}
              <div className="mt-5 space-y-6">
                {groups.map(([category, list]) => (
                  <div key={category}>
                    <h3 className="text-xs font-semibold tracking-wide text-muted uppercase">{category}</h3>
                    <ul className="mt-2 divide-y divide-line rounded-xl border border-line bg-surface">
                      {list.map((app) => (
                        <li key={app.id} className="px-4 py-3">
                          <AppLink app={app} />
                          <p className="mt-0.5 text-sm text-muted">{app.summary}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}
