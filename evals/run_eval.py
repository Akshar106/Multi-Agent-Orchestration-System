"""
Router Evaluation — golden test set
===================================
Run from the repo root:
    python evals/run_eval.py                          # full set, live LLM
    python evals/run_eval.py --no-llm                 # LLM switched off (what users get when it's down)
    python evals/run_eval.py --split holdout          # only the holdout cases
    python evals/run_eval.py --ids canvas-01 multi-03 # a few cases
    python evals/run_eval.py --fail-under 0.85        # exit 1 if overall accuracy is lower (CI gate)
    python evals/run_eval.py --compare A.json B.json  # side-by-side of two saved reports

Unlike test.py, every case goes through the same steps app.py runs:
sanitize → quality gate → intent split → routing.

Scoring
-------
Route cases (expect)   pass only if every expected slot is routed confidently
                       and no other app is.
Decline cases          pass if nothing is routed confidently; "exact" also
                       requires the right kind of decline (out_of_scope, no_app ...).
wrong_app              an app outside the expected ones was shown as the
                       confident answer. This is the error that sends a student
                       to the wrong place, so it is reported on its own.
top3_recall            the expected apps appear among the confident answers or
                       the "did you mean" suggestions.

Adding another architecture
---------------------------
Write a class with  run(query, role) -> outcome  (see CurrentPipeline.run for the
shape), add it to PIPELINES, then run with --pipeline <name> and --compare.
"""

import os
import sys
import json
import time
import argparse
import threading
import subprocess
from datetime import datetime
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "evals"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from dataset import load_cases, validate, GOLDEN_PATH

REPORTS_DIR = os.path.join(ROOT, "evals", "reports")


# =============================================================================
# PIPELINES
# =============================================================================
class LLMStats:
    def __init__(self):
        self.calls  = 0
        self.failed = 0
        self.lock   = threading.Lock()


def _install_llm_hook(stats: LLMStats, no_llm: bool) -> None:
    """
    Counts every LLM call made by the quality gate, the intent splitter and
    Tier 3. With no_llm, every call returns None — the same thing the code sees
    when the ReaLLM endpoint is down, so the fallbacks get exercised.
    """
    import llm_client
    import orchestrator
    import router

    real_call = llm_client.call_reallm

    def counted_call(system_prompt, user_prompt, *args, **kwargs):
        response = None if no_llm else real_call(system_prompt, user_prompt, *args, **kwargs)
        with stats.lock:
            stats.calls  += 1
            stats.failed += response is None
        return response

    orchestrator.call_reallm = counted_call
    router.call_reallm       = counted_call


class CurrentPipeline:
    """The production flow in app.py: sanitize → quality gate → split → route."""

    name = "current"

    def __init__(self, stats: LLMStats, no_llm: bool):
        _install_llm_hook(stats, no_llm)
        from agent_registry_loader import load_agents
        from router import AgentRouter
        from orchestrator import IntentOrchestrator, init_quality_gate

        agents = load_agents(os.path.join(ROOT, "agent_registry.json"))
        self.orchestrator = IntentOrchestrator(AgentRouter(agents))
        init_quality_gate(agents)

    def run(self, query: str, role: str) -> dict:
        """
        Returns
          blocked  None, or why the request stopped before routing:
                   invalid | gibberish | out_of_scope | no_app | vague
          intents  [{text, status, app, candidates, tier, confidence}]
                   status: routed (confident answer) | clarify (low confidence,
                   "did you mean") | rejected (out of scope / LLM abstained)
        """
        from orchestrator import sanitize_query, assess_query_quality

        try:
            query = sanitize_query(query)
        except ValueError:
            return {"blocked": "invalid", "intents": []}
        if not query:
            return {"blocked": "invalid", "intents": []}

        quality = assess_query_quality(query)["quality"]
        if quality != "valid":
            return {"blocked": "out_of_scope" if quality == "oos" else quality, "intents": []}

        intents = self.orchestrator.split_intents(query)
        results = self.orchestrator.route_intents(intents, user_role=role)

        rows = []
        for r in results:
            if r["routed_by"] in ("rejected", "llm_abstained"):
                status = "rejected"
            elif r["needs_clarification"]:
                status = "clarify"
            else:
                status = "routed"
            rows.append({
                "text":       r["intent"],
                "status":     status,
                "app":        r["agent"].id if (status == "routed" and r["agent"]) else None,
                "candidates": [c["id"] for c in r.get("candidates", [])],
                "tier":       r["routed_by"],
                "confidence": r["confidence"],
            })
        return {"blocked": None, "intents": rows}


class V2Pipeline:
    """The new oneiu_router engine: retrieve candidates → one LLM decision → guardrails."""

    name = "v2"

    def __init__(self, stats: LLMStats, no_llm: bool):
        from oneiu_router.engine import RouterEngine
        from oneiu_router.llm import LLMUnavailable

        self.engine = RouterEngine.from_settings(with_store=False)
        real_call   = self.engine.llm.complete_json

        def counted_call(*args, **kwargs):
            try:
                if no_llm:
                    raise LLMUnavailable("disabled for this eval run")
                return real_call(*args, **kwargs)
            except Exception:
                with stats.lock:
                    stats.failed += 1
                raise
            finally:
                with stats.lock:
                    stats.calls += 1

        self.engine.llm.complete_json = counted_call

    def run(self, query: str, role: str) -> dict:
        r    = self.engine.route(query, role)
        tier = r.meta.decided_by
        if r.status in ("invalid", "gibberish", "out_of_scope", "no_app"):
            return {"blocked": r.status, "intents": []}
        if r.status in ("clarify", "suggest"):
            return {"blocked": None, "intents": [{
                "text": query, "status": "clarify", "app": None,
                "candidates": [s.id for s in r.suggestions], "tier": tier, "confidence": 0.0}]}
        return {"blocked": None, "intents": [{
            "text":       t.text,
            "status":     "routed" if t.app else "rejected",
            "app":        t.app.id if t.app else None,
            "candidates": [a.id for a in t.alternatives],
            "tier":       tier,
            "confidence": 0.0,
        } for t in r.tasks]}


PIPELINES = {
    "current": CurrentPipeline,
    "v2":      V2Pipeline,
}


# =============================================================================
# SCORING
# =============================================================================
def observed_decline(outcome: dict) -> str:
    """Which kind of decline the user saw: gibberish, out_of_scope, no_app, vague, or routed."""
    if outcome["blocked"]:
        return "gibberish" if outcome["blocked"] == "invalid" else outcome["blocked"]
    statuses = {i["status"] for i in outcome["intents"]}
    if "routed" in statuses:
        return "routed"
    if statuses == {"rejected"}:
        return "out_of_scope"
    return "vague"


def score_case(case: dict, outcome: dict) -> dict:
    routed    = {i["app"] for i in outcome["intents"] if i["status"] == "routed"}
    suggested = {c for i in outcome["intents"] for c in i["candidates"]}

    if "decline" in case:
        seen = observed_decline(outcome)
        return {
            "verdict":   "pass" if not routed else "wrong_app",
            "exact":     seen in case["decline"],
            "observed":  seen,
            "routed":    sorted(routed),
            "wrong":     sorted(routed),
        }

    slots      = [set(s) for s in case["expect"]]
    acceptable = set().union(*slots)
    wrong      = routed - acceptable
    hits       = [bool(slot & routed) for slot in slots]
    passed     = all(hits) and not wrong
    return {
        "verdict":     "pass" if passed else ("wrong_app" if wrong else "missed"),
        "exact":       passed,
        "observed":    "routed" if routed else observed_decline(outcome),
        "routed":      sorted(routed),
        "wrong":       sorted(wrong),
        "slot_recall": sum(hits) / len(slots),
        "top3":        all(slot & (routed | suggested) for slot in slots),
    }


def _pct(values) -> float | None:
    values = list(values)
    return round(sum(values) / len(values), 4) if values else None


def _percentile(sorted_values: list, p: float) -> float | None:
    if not sorted_values:
        return None
    return sorted_values[min(len(sorted_values) - 1, int(len(sorted_values) * p))]


def summarize(rows: list[dict]) -> dict:
    route   = [r for r in rows if "expect" in r["case"]]
    decline = [r for r in rows if "decline" in r["case"]]
    lat     = sorted(r["latency_ms"] for r in rows)
    return {
        "cases":          len(rows),
        "accuracy":       _pct(r["score"]["verdict"] == "pass" for r in rows),
        "wrong_app_rate": _pct(r["score"]["verdict"] == "wrong_app" for r in rows),
        "errors":         sum(1 for r in rows if r.get("error")),
        "route": {
            "cases":          len(route),
            "accuracy":       _pct(r["score"]["verdict"] == "pass" for r in route),
            "slot_recall":    _pct(r["score"]["slot_recall"] for r in route),
            "top3_recall":    _pct(r["score"]["top3"] for r in route),
            "wrong_app_rate": _pct(r["score"]["verdict"] == "wrong_app" for r in route),
        },
        "decline": {
            "cases":          len(decline),
            "accuracy":       _pct(r["score"]["verdict"] == "pass" for r in decline),
            "exact_accuracy": _pct(r["score"]["exact"] for r in decline),
            "wrong_app_rate": _pct(r["score"]["verdict"] == "wrong_app" for r in decline),
        },
        "latency_ms": {
            "p50": _percentile(lat, 0.50),
            "p95": _percentile(lat, 0.95),
            "max": lat[-1] if lat else None,
        },
    }


def slice_accuracy(rows: list[dict], key_fn) -> dict:
    groups = defaultdict(list)
    for r in rows:
        for key in key_fn(r):
            groups[key].append(r["score"]["verdict"] == "pass")
    return {k: {"cases": len(v), "accuracy": _pct(v)} for k, v in sorted(groups.items())}


# =============================================================================
# RUN
# =============================================================================
def run(pipeline_name: str, cases: list[dict], workers: int, no_llm: bool) -> dict:
    if no_llm:
        # llm_client refuses to import without these; they are never used.
        for var in ("REALLM_API_KEY", "REALLM_URL", "REALLM_MODEL_NAME"):
            os.environ.setdefault(var, "unused")

    stats = LLMStats()
    print(f"  Loading pipeline '{pipeline_name}'...")
    pipeline = PIPELINES[pipeline_name](stats, no_llm)

    def _one(case):
        t0 = time.perf_counter()
        try:
            outcome, error = pipeline.run(case["query"], case["role"]), None
        except Exception as e:
            outcome, error = {"blocked": None, "intents": []}, f"{type(e).__name__}: {e}"
        latency = round((time.perf_counter() - t0) * 1000, 1)
        score = score_case(case, outcome)
        if error:
            score["verdict"] = "error"
        return {"case": case, "outcome": outcome, "score": score,
                "latency_ms": latency, "error": error}

    print(f"  Running {len(cases)} cases with {workers} worker(s)"
          f"{' — LLM disabled' if no_llm else ''}...")
    rows, t_start = [], time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(_one, c) for c in cases]
        for n, future in enumerate(as_completed(futures), 1):
            rows.append(future.result())
            if n % 50 == 0 or n == len(cases):
                print(f"    {n}/{len(cases)}  ({time.perf_counter() - t_start:.0f}s)")
    order = {c["id"]: i for i, c in enumerate(cases)}
    rows.sort(key=lambda r: order[r["case"]["id"]])

    single = [r for r in rows if r["case"]["kind"] == "single"]
    return {
        "meta": {
            "pipeline":   pipeline_name,
            "no_llm":     no_llm,
            "timestamp":  datetime.now().isoformat(timespec="seconds"),
            "git":        _git_revision(),
            "golden_set": os.path.relpath(GOLDEN_PATH, ROOT),
            "workers":    workers,
            "llm_calls":  stats.calls,
            "llm_failed": stats.failed,
            "wall_s":     round(time.perf_counter() - t_start, 1),
        },
        "summary": {
            "all":     summarize(rows),
            "dev":     summarize([r for r in rows if r["case"]["split"] == "dev"]),
            "holdout": summarize([r for r in rows if r["case"]["split"] == "holdout"]),
        },
        "slices": {
            "kind": slice_accuracy(rows, lambda r: [r["case"]["kind"]]),
            "tag":  slice_accuracy(rows, lambda r: r["case"]["tags"]),
            "role": slice_accuracy(rows, lambda r: [r["case"]["role"]]),
            "src":  slice_accuracy(rows, lambda r: [r["case"]["src"]]),
            "app":  slice_accuracy(single, lambda r: [r["case"]["expect"][0][0]]),
            "tier": dict(Counter(i["tier"] for r in rows for i in r["outcome"]["intents"])),
            "blocked_by_quality_gate": dict(Counter(
                r["outcome"]["blocked"] for r in rows if r["outcome"]["blocked"])),
        },
        "cases": [
            {
                "id":         r["case"]["id"],
                "split":      r["case"]["split"],
                "kind":       r["case"]["kind"],
                "role":       r["case"]["role"],
                "tags":       r["case"]["tags"],
                "query":      r["case"]["query"],
                "expect":     r["case"].get("expect"),
                "decline":    r["case"].get("decline"),
                "verdict":    r["score"]["verdict"],
                "score":      r["score"],
                "outcome":    r["outcome"],
                "latency_ms": r["latency_ms"],
                "error":      r["error"],
            }
            for r in rows
        ],
    }


def _git_revision() -> str | None:
    try:
        rev   = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                        cwd=ROOT, text=True).strip()
        dirty = subprocess.call(["git", "diff", "--quiet", "--", "*.py", "*.json"], cwd=ROOT) != 0
        return rev + ("-dirty" if dirty else "")
    except Exception:
        return None


# =============================================================================
# REPORTING
# =============================================================================
def _fmt(value, pct=True) -> str:
    if value is None:
        return "—"
    return f"{value * 100:5.1f}%" if pct else f"{value:6.0f}"


HEADLINE = [
    ("Overall accuracy",          ("accuracy",),                    True),
    ("Wrong app shown",           ("wrong_app_rate",),              True),
    ("Route: all apps correct",   ("route", "accuracy"),            True),
    ("Route: slot recall",        ("route", "slot_recall"),         True),
    ("Route: in top-3 / suggest", ("route", "top3_recall"),         True),
    ("Decline: nothing routed",   ("decline", "accuracy"),          True),
    ("Decline: right kind",       ("decline", "exact_accuracy"),    True),
    ("Latency p50 (ms)",          ("latency_ms", "p50"),            False),
    ("Latency p95 (ms)",          ("latency_ms", "p95"),            False),
]


def _get(summary: dict, path: tuple):
    for key in path:
        summary = summary.get(key) if isinstance(summary, dict) else None
    return summary


def print_report(report: dict, show_failures: int) -> None:
    meta, summary, slices = report["meta"], report["summary"], report["slices"]
    print(f"\n  {'=' * 72}")
    print(f"  Pipeline: {meta['pipeline']}{' (LLM disabled)' if meta['no_llm'] else ''}"
          f"   git {meta['git']}   {meta['timestamp']}")
    print(f"  LLM calls: {meta['llm_calls']} ({meta['llm_failed']} returned nothing)"
          f"   wall time {meta['wall_s']}s")
    print(f"  {'=' * 72}")
    print(f"  {'':<28}{'all':>9}{'dev':>9}{'holdout':>9}")
    print(f"  {'cases':<28}" + "".join(f"{summary[s]['cases']:>9}" for s in ("all", "dev", "holdout")))
    for label, path, pct in HEADLINE:
        print(f"  {label:<28}" + "".join(f"{_fmt(_get(summary[s], path), pct):>9}"
                                         for s in ("all", "dev", "holdout")))

    def show(title, data, limit=None, worst_first=False):
        items = list(data.items())
        if worst_first:
            items.sort(key=lambda kv: (kv[1]["accuracy"], -kv[1]["cases"]))
        print(f"\n  {title}")
        for k, v in items[:limit]:
            print(f"    {k:<30}{v['cases']:>5}  {_fmt(v['accuracy'])}")

    show("By kind", slices["kind"])
    show("By tag", slices["tag"])
    show("By role", slices["role"])
    show("Weakest apps (single-intent cases)", slices["app"], limit=8, worst_first=True)
    print("\n  Routing tier per intent: "
          + ", ".join(f"{k} {v}" for k, v in sorted(slices["tier"].items(), key=lambda kv: -kv[1])))
    print("  Stopped by quality gate: "
          + (", ".join(f"{k} {v}" for k, v in slices["blocked_by_quality_gate"].items()) or "none"))

    failures = [c for c in report["cases"] if c["verdict"] != "pass"]
    if failures and show_failures:
        print(f"\n  Failures ({len(failures)}; showing {min(len(failures), show_failures)})")
        for c in failures[:show_failures]:
            want = (" + ".join("/".join(s) for s in c["expect"]) if c["expect"]
                    else "decline:" + "/".join(c["decline"]))
            got  = ", ".join(c["score"]["routed"]) or c["score"]["observed"]
            print(f"    [{c['split'][:4]}] {c['id']:<14} {c['verdict']:<9} want {want}")
            print(f"    {'':<21}         got  {got}   ← {c['query'][:70]}")
            if c["error"]:
                print(f"    {'':<21}         error {c['error'][:90]}")


def compare(path_a: str, path_b: str) -> None:
    with open(path_a) as f:
        a = json.load(f)
    with open(path_b) as f:
        b = json.load(f)

    def name(r):
        return f"{r['meta']['pipeline']}{'/no-llm' if r['meta']['no_llm'] else ''}"

    print(f"\n  A = {name(a)}  ({os.path.basename(path_a)})")
    print(f"  B = {name(b)}  ({os.path.basename(path_b)})")
    for split in ("all", "holdout"):
        print(f"\n  [{split}]{'':<21}{'A':>9}{'B':>9}{'B − A':>9}")
        for label, path, pct in HEADLINE:
            va, vb = _get(a["summary"][split], path), _get(b["summary"][split], path)
            delta = (vb - va) if (va is not None and vb is not None) else None
            d = "—" if delta is None else (f"{delta * 100:+5.1f}" if pct else f"{delta:+6.0f}")
            print(f"  {label:<28}{_fmt(va, pct):>9}{_fmt(vb, pct):>9}{d:>9}")

    verdict_a = {c["id"]: c["verdict"] for c in a["cases"]}
    verdict_b = {c["id"]: c["verdict"] for c in b["cases"]}
    common    = verdict_a.keys() & verdict_b.keys()
    fixed     = sorted(i for i in common if verdict_a[i] != "pass" and verdict_b[i] == "pass")
    broken    = sorted(i for i in common if verdict_a[i] == "pass" and verdict_b[i] != "pass")
    print(f"\n  Fixed in B ({len(fixed)}): {', '.join(fixed) or '—'}")
    print(f"  Broken in B ({len(broken)}): {', '.join(broken) or '—'}\n")


# =============================================================================
# CLI
# =============================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the router against the golden test set.")
    parser.add_argument("--pipeline", default="current", choices=sorted(PIPELINES))
    parser.add_argument("--split", default="all", choices=["all", "dev", "holdout"])
    parser.add_argument("--ids", nargs="+", help="only run these case ids")
    parser.add_argument("--no-llm", action="store_true", help="make every LLM call fail")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", help="report path (default: evals/reports/<time>-<pipeline>.json)")
    parser.add_argument("--show-failures", type=int, default=40)
    parser.add_argument("--fail-under", type=float, help="exit 1 if overall accuracy is below this")
    parser.add_argument("--compare", nargs=2, metavar=("A", "B"), help="compare two saved reports")
    args = parser.parse_args()

    if args.compare:
        compare(*args.compare)
        return

    cases = load_cases()
    errors, _ = validate(cases)
    if errors:
        print("  Golden set is invalid — run: python evals/dataset.py")
        sys.exit(1)
    if args.split != "all":
        cases = [c for c in cases if c["split"] == args.split]
    if args.ids:
        cases = [c for c in cases if c["id"] in set(args.ids)]
    if not cases:
        print("  No cases selected.")
        sys.exit(1)

    report = run(args.pipeline, cases, args.workers, args.no_llm)
    print_report(report, args.show_failures)

    out = args.out or os.path.join(
        REPORTS_DIR,
        f"{datetime.now():%Y%m%d-%H%M%S}-{args.pipeline}{'-nollm' if args.no_llm else ''}.json",
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\n  Report saved → {os.path.relpath(out, ROOT)}\n")

    if args.fail_under is not None and report["summary"]["all"]["accuracy"] < args.fail_under:
        print(f"  FAIL: accuracy {report['summary']['all']['accuracy']:.3f} < {args.fail_under}")
        sys.exit(1)


if __name__ == "__main__":
    main()
