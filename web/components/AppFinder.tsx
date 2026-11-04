"use client";

import { useEffect, useRef, useState } from "react";

import { ApiError, MAX_QUERY_CHARS, routeQuery } from "@/lib/api";
import type { Role, RouteResponse } from "@/lib/types";
import Results from "./Results";
import { focusRing } from "./links";

const ROLES: { value: Role; label: string }[] = [
  { value: "student", label: "Student" },
  { value: "faculty", label: "Faculty" },
  { value: "staff", label: "Staff" },
];

const EXAMPLES: Record<Role, string[]> = {
  student: ["Pay my tuition bill", "Add a class for spring", "Set up Duo on my new phone", "Apply for on-campus housing"],
  faculty: ["Submit final grades", "Post an announcement to my class", "Reserve a classroom", "Get reimbursed for a conference trip"],
  staff: ["Submit my timesheet", "Download my W-2", "Create a purchase requisition", "Update my direct deposit"],
};

const ROLE_KEY = "oneiu.role";

type Phase =
  | { kind: "idle" }
  | { kind: "loading"; query: string }
  | { kind: "done"; query: string; response: RouteResponse }
  | { kind: "error"; query: string; message: string };

export default function AppFinder() {
  const [role, setRole] = useState<Role>("student");
  const [query, setQuery] = useState("");
  const [phase, setPhase] = useState<Phase>({ kind: "idle" });
  const [recent, setRecent] = useState<string[]>([]);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const resultsRef = useRef<HTMLHeadingElement>(null);

  // Remember the role on this device. Queries are deliberately not stored:
  // campus computers are shared.
  useEffect(() => {
    try {
      const saved = localStorage.getItem(ROLE_KEY);
      if (saved === "student" || saved === "faculty" || saved === "staff") setRole(saved);
    } catch {}
  }, []);

  // Move focus to the answer (for screen readers) and bring it to the top of the screen —
  // on phones it otherwise lands just below the fold.
  useEffect(() => {
    if (phase.kind !== "done" && phase.kind !== "error") return;
    const el = resultsRef.current;
    if (!el) return;
    el.focus({ preventScroll: true });
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView({ block: "start", behavior: reduce ? "auto" : "smooth" });
  }, [phase]);

  function chooseRole(next: Role) {
    setRole(next);
    try {
      localStorage.setItem(ROLE_KEY, next);
    } catch {}
  }

  async function search(text: string) {
    const q = text.trim();
    if (!q || phase.kind === "loading") return;
    setQuery(q);
    setPhase({ kind: "loading", query: q });
    try {
      const response = await routeQuery(q, role);
      setPhase({ kind: "done", query: q, response });
      setRecent((prev) => [q, ...prev.filter((p) => p !== q)].slice(0, 5));
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "Something went wrong. Please try again.";
      setPhase({ kind: "error", query: q, message });
    }
  }

  function refine() {
    const el = inputRef.current;
    if (!el) return;
    el.focus();
    el.setSelectionRange(el.value.length, el.value.length);
  }

  const loading = phase.kind === "loading";

  return (
    <div className="space-y-6">
      <form
        className="space-y-4 rounded-2xl border border-line bg-surface p-5 shadow-sm sm:p-6"
        onSubmit={(e) => {
          e.preventDefault();
          search(query);
        }}
      >
        <fieldset>
          <legend className="text-sm font-medium">I am a…</legend>
          <div className="mt-2 inline-flex rounded-lg border border-line p-1" role="radiogroup">
            {ROLES.map((r) => (
              <label
                key={r.value}
                className={`cursor-pointer rounded-md px-3.5 py-1.5 text-sm font-medium transition-colors has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent ${
                  role === r.value ? "bg-accent text-on-accent" : "text-muted hover:text-ink"
                }`}
              >
                <input
                  type="radio"
                  name="role"
                  value={r.value}
                  checked={role === r.value}
                  onChange={() => chooseRole(r.value)}
                  className="sr-only"
                />
                {r.label}
              </label>
            ))}
          </div>
        </fieldset>

        <div>
          <label htmlFor="query" className="text-sm font-medium">
            What do you need to do?
          </label>
          <textarea
            id="query"
            ref={inputRef}
            value={query}
            maxLength={MAX_QUERY_CHARS}
            rows={3}
            placeholder="e.g. I need to pay my tuition and set up Duo on my new phone"
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                search(query);
              }
            }}
            aria-describedby="query-hint"
            className={`mt-2 block w-full resize-y rounded-lg border border-line bg-page px-3.5 py-3 text-base placeholder:text-muted ${focusRing}`}
          />
          <div id="query-hint" className="mt-1.5 flex justify-between text-xs text-muted">
            <span>You can ask for several things at once. Press Enter to search, Shift + Enter for a new line.</span>
            <span aria-hidden="true">
              {query.length}/{MAX_QUERY_CHARS}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className={`rounded-lg bg-accent px-5 py-2.5 font-semibold text-on-accent transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`}
          >
            {loading ? "Finding your app…" : "Find my app"}
          </button>
        </div>

        <div>
          <p className="text-xs font-medium text-muted">Try:</p>
          <ul className="mt-1.5 flex flex-wrap gap-2">
            {EXAMPLES[role].map((ex) => (
              <li key={ex}>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => search(ex)}
                  className={`rounded-full border border-line px-3 py-1 text-sm hover:border-accent hover:text-accent disabled:opacity-50 ${focusRing}`}
                >
                  {ex}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </form>

      <div aria-live="polite" aria-busy={loading}>
        {loading && <LoadingCard />}
        {phase.kind === "error" && (
          <section className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
            <h2 ref={resultsRef} tabIndex={-1} className="scroll-mt-8 text-lg font-semibold outline-none">
              We couldn&apos;t get an answer
            </h2>
            <p className="mt-1 text-muted">{phase.message}</p>
            <button
              type="button"
              onClick={() => search(phase.query)}
              className={`mt-4 rounded-lg border border-line px-4 py-2 font-medium hover:border-accent hover:text-accent ${focusRing}`}
            >
              Try again
            </button>
          </section>
        )}
        {phase.kind === "done" && (
          <Results response={phase.response} headingRef={resultsRef} onRefine={refine} />
        )}
      </div>

      {recent.length > 1 && !loading && (
        <div>
          <h2 className="text-xs font-medium text-muted">Recent searches</h2>
          <ul className="mt-1.5 flex flex-wrap gap-2">
            {recent.slice(1).map((r) => (
              <li key={r}>
                <button
                  type="button"
                  onClick={() => search(r)}
                  className={`max-w-xs truncate rounded-full border border-line px-3 py-1 text-sm text-muted hover:text-ink ${focusRing}`}
                >
                  {r}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function LoadingCard() {
  return (
    <div className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
      <p className="text-sm text-muted">Finding the right app…</p>
      <div className="mt-4 space-y-3 animate-pulse" aria-hidden="true">
        <div className="h-5 w-2/5 rounded bg-line" />
        <div className="h-4 w-4/5 rounded bg-line" />
        <div className="h-10 w-44 rounded-lg bg-line" />
      </div>
    </div>
  );
}
