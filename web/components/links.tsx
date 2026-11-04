import type { AppRef } from "@/lib/types";

export const SUPPORT_URL = "https://uits.iu.edu/get-help/index.html";

export const focusRing =
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";

/** A link to an IU application. Apps open in a new tab so the user keeps their results. */
export function AppLink({ app, className = "" }: { app: AppRef; className?: string }) {
  return (
    <a
      href={app.url}
      target="_blank"
      rel="noopener noreferrer"
      className={`font-medium text-accent underline underline-offset-2 hover:text-accent-hover ${focusRing} ${className}`}
    >
      {app.name}
      <span className="sr-only"> (opens in a new tab)</span>
    </a>
  );
}

/** A full-width button-styled link that opens an app. */
export function OpenAppButton({ app }: { app: AppRef }) {
  return (
    <a
      href={app.url}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2.5 font-semibold text-on-accent transition-colors hover:bg-accent-hover ${focusRing}`}
    >
      Open {app.name}
      <span aria-hidden="true">↗</span>
      <span className="sr-only"> (opens in a new tab)</span>
    </a>
  );
}
