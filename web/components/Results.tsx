"use client";

import { useState, type RefObject } from "react";

import { sendFeedback } from "@/lib/api";
import type { AppRef, RouteResponse, TaskResult } from "@/lib/types";
import { AppLink, OpenAppButton, SUPPORT_URL, focusRing } from "./links";

interface Props {
  response: RouteResponse;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onRefine: () => void;
}

const heading = "scroll-mt-8 text-lg font-semibold outline-none";

export default function Results({ response, headingRef, onRefine }: Props) {
  const r = response;

  if (r.status === "routed") {
    const routed = r.tasks.filter((t) => t.app).length;
    return (
      <section className="space-y-4">
        <h2 ref={headingRef} tabIndex={-1} className={heading}>
          {routed > 1 ? `Here are the apps for your ${routed} tasks` : "Here's where to go"}
        </h2>
        {r.tasks.map((task, i) =>
          task.app ? (
            <TaskCard key={i} task={task} app={task.app} index={i} requestId={r.request_id} showTask={r.tasks.length > 1} />
          ) : (
            <NoAppForTask key={i} text={task.text} />
          ),
        )}
        <DevMeta response={r} />
      </section>
    );
  }

  if (r.status === "clarify") {
    return (
      <Panel tone="warn">
        <h2 ref={headingRef} tabIndex={-1} className={heading}>
          Can you tell us a bit more?
        </h2>
        <p className="mt-1">{r.clarifying_question}</p>
        <button
          type="button"
          onClick={onRefine}
          className={`mt-4 rounded-lg bg-accent px-4 py-2 font-semibold text-on-accent hover:bg-accent-hover ${focusRing}`}
        >
          Add details
        </button>
        <SuggestionList apps={r.suggestions} label="Or open one of these:" />
        <DevMeta response={r} />
      </Panel>
    );
  }

  if (r.status === "suggest") {
    return (
      <Panel tone="warn">
        <h2 ref={headingRef} tabIndex={-1} className={heading}>
          Here are the closest matches
        </h2>
        <p className="mt-1">{r.message}</p>
        <SuggestionList apps={r.suggestions} />
        <DevMeta response={r} />
      </Panel>
    );
  }

  const titles: Record<string, string> = {
    no_app: "There's no One.IU app for that",
    out_of_scope: "That's outside what One.IU covers",
    gibberish: "We couldn't read that",
    invalid: "Let's try that again",
  };
  return (
    <Panel tone="info">
      <h2 ref={headingRef} tabIndex={-1} className={heading}>
        {titles[r.status]}
      </h2>
      <p className="mt-1">{r.message}</p>
      {(r.status === "no_app" || r.status === "out_of_scope") && (
        <p className="mt-3">
          <a className={`font-medium underline underline-offset-2 ${focusRing}`} href={SUPPORT_URL}>
            Contact the UITS Support Center
          </a>
        </p>
      )}
      <DevMeta response={r} />
    </Panel>
  );
}

function TaskCard({
  task, app, index, requestId, showTask,
}: { task: TaskResult; app: AppRef; index: number; requestId: string; showTask: boolean }) {
  return (
    <article className="rounded-2xl border border-line bg-surface p-5 shadow-sm sm:p-6">
      {showTask && <p className="text-sm text-muted">For &ldquo;{task.text}&rdquo;</p>}
      <h3 className="mt-1 text-xl font-semibold">{app.name}</h3>
      {task.reason && <p className="mt-1 text-muted">{task.reason}</p>}
      <div className="mt-4">
        <OpenAppButton app={app} />
      </div>
      {task.alternatives.length > 0 && (
        <p className="mt-4 text-sm text-muted">
          Not quite? Try{" "}
          {task.alternatives.map((alt, i) => (
            <span key={alt.id}>
              {i > 0 && " or "}
              <AppLink app={alt} />
            </span>
          ))}
          .
        </p>
      )}
      <Feedback requestId={requestId} taskIndex={index} appId={app.id} />
    </article>
  );
}

function Feedback({ requestId, taskIndex, appId }: { requestId: string; taskIndex: number; appId: string }) {
  const [given, setGiven] = useState<boolean | null>(null);

  function send(helpful: boolean) {
    setGiven(helpful);
    // Feedback is best effort — a failure here shouldn't interrupt the user.
    sendFeedback(requestId, taskIndex, appId, helpful).catch(() => {});
  }

  if (given !== null) {
    return (
      <p className="mt-4 border-t border-line pt-3 text-sm text-muted" role="status">
        {given ? "Thanks for letting us know." : "Thanks — this helps us improve the App Finder."}
      </p>
    );
  }
  return (
    <div className="mt-4 flex items-center gap-2 border-t border-line pt-3 text-sm">
      <span className="text-muted">Was this the right app?</span>
      {[true, false].map((helpful) => (
        <button
          key={String(helpful)}
          type="button"
          onClick={() => send(helpful)}
          className={`rounded-md border border-line px-3 py-1 font-medium hover:border-accent hover:text-accent ${focusRing}`}
        >
          {helpful ? "Yes" : "No"}
        </button>
      ))}
    </div>
  );
}

function NoAppForTask({ text }: { text: string }) {
  return (
    <Panel tone="info">
      <p className="text-sm">For &ldquo;{text}&rdquo;</p>
      <p className="mt-1 font-medium">No One.IU app handles this part.</p>
      <p className="mt-1 text-sm">
        The IU office responsible for it, or the{" "}
        <a className={`underline underline-offset-2 ${focusRing}`} href={SUPPORT_URL}>
          UITS Support Center
        </a>
        , can point you in the right direction.
      </p>
    </Panel>
  );
}

function SuggestionList({ apps, label = "Closest matches:" }: { apps: AppRef[]; label?: string }) {
  if (!apps.length) return null;
  return (
    <div className="mt-5">
      <p className="text-sm font-medium">{label}</p>
      <ul className="mt-2 space-y-2">
        {apps.map((app) => (
          <li key={app.id}>
            <AppLink app={app} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function Panel({ tone, children }: { tone: "warn" | "info"; children: React.ReactNode }) {
  const colors = tone === "warn" ? "bg-warn-soft text-warn-ink" : "bg-info-soft text-info-ink";
  return <section className={`rounded-2xl p-5 sm:p-6 ${colors}`}>{children}</section>;
}

/** Routing details for developers; hidden in production builds. */
function DevMeta({ response }: { response: RouteResponse }) {
  if (process.env.NODE_ENV === "production") return null;
  const m = response.meta;
  return (
    <p className="text-xs text-muted">
      dev: decided by {m.decided_by} in {Math.round(m.latency_ms)} ms
      {m.degraded && " (LLM unavailable)"} · catalog {m.catalog_version}
    </p>
  );
}
