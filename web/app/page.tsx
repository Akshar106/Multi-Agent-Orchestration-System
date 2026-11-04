import AppFinder from "@/components/AppFinder";
import AppDirectory from "@/components/AppDirectory";
import { SUPPORT_URL } from "@/components/links";

export default function Home() {
  return (
    <>
      <div className="h-1.5 bg-accent" aria-hidden="true" />
      <header className="mx-auto max-w-2xl px-4 pt-10 pb-6 sm:pt-14">
        <p className="text-sm font-semibold tracking-wide text-accent uppercase">One.IU</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight sm:text-4xl">App Finder</h1>
        <p className="mt-2 text-muted">
          Tell us what you need to do and we&apos;ll point you to the right IU application.
        </p>
      </header>

      <main className="mx-auto max-w-2xl px-4 pb-16">
        <AppFinder />
        <AppDirectory />
      </main>

      <footer className="border-t border-line">
        <p className="mx-auto max-w-2xl px-4 py-6 text-sm text-muted">
          Can&apos;t find what you need?{" "}
          <a className="font-medium text-accent underline underline-offset-2 hover:text-accent-hover" href={SUPPORT_URL}>
            Contact the UITS Support Center
          </a>
          .
        </p>
      </footer>
    </>
  );
}
