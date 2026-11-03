"""
Golden Test Set — loader and validator
======================================
Run from the repo root:
    python evals/dataset.py          # validate golden_set.yaml and print coverage

Checks
------
- every case has an id, a query, and exactly one of expect / decline
- ids and queries are unique
- every app id exists in agent_registry.json; roles, tags and decline kinds are known
- no query is a copy or light edit of a phrasing in route_utterances.py
  (that would test memorisation, not routing)

Dev / holdout split
-------------------
Each case lands in "dev" or "holdout" from a hash of its id (~30% holdout), so
the split is stable and needs no bookkeeping. Tune thresholds, utterances and
prompts by looking at dev failures only; the holdout number is the honest one.
"""

import os
import re
import sys
import json
import hashlib
from collections import Counter

import yaml
from rapidfuzz import fuzz, process

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

GOLDEN_PATH   = os.path.join(ROOT, "evals", "golden_set.yaml")
REGISTRY_PATH = os.path.join(ROOT, "agent_registry.json")

ROLES         = {"student", "faculty", "staff"}
DECLINE_KINDS = {"out_of_scope", "no_app", "vague", "gibberish"}
TAGS          = {"typo", "jargon", "adversarial", "role", "distractor",
                 "partial_no_app", "no_conjunction", "long"}
SOURCES       = {"new", "test_py", "logs"}
CASE_KEYS     = {"id", "query", "role", "expect", "decline", "tags", "src", "note"}

HOLDOUT_PCT    = 30
LEAK_ERROR     = 90   # fuzz.ratio against any route utterance → reject the case
LEAK_WARN      = 82   # close enough to be worth a look
MIN_APP_CASES  = 4    # single-intent cases each app should have


def split_of(case_id: str) -> str:
    bucket = int(hashlib.sha1(case_id.encode()).hexdigest(), 16) % 100
    return "holdout" if bucket < HOLDOUT_PCT else "dev"


def kind_of(case: dict) -> str:
    """single | multi | out_of_scope | no_app | vague | gibberish"""
    if "decline" in case:
        return case["decline"][0]
    if len(case["expect"]) > 1 or "partial_no_app" in case["tags"]:
        return "multi"
    return "single"


def load_cases(path: str = GOLDEN_PATH) -> list[dict]:
    """
    Loads the golden set and normalises each case:
      expect  → list of slots, each a list of acceptable app ids
      decline → list of acceptable decline kinds
    and fills in role / tags / src defaults plus the derived split and kind.
    """
    with open(path, "r") as f:
        raw = yaml.safe_load(f)

    cases = []
    for item in raw:
        case = dict(item)
        case.setdefault("role", "student")
        case.setdefault("tags", [])
        case.setdefault("src", "new")
        if "expect" in case:
            case["expect"] = [s if isinstance(s, list) else [s] for s in case["expect"]]
        if isinstance(case.get("decline"), str):
            case["decline"] = [case["decline"]]
        case["split"] = split_of(str(case.get("id", "")))
        case["kind"]  = kind_of(case) if ("expect" in case) != ("decline" in case) else "invalid"
        cases.append(case)
    return cases


def _normalise(text: str) -> str:
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def validate(cases: list[dict]) -> tuple[list[str], list[str]]:
    """Returns (errors, warnings). Errors mean the set must not be used as-is."""
    from route_utterances import ROUTE_UTTERANCES

    with open(REGISTRY_PATH, "r") as f:
        app_ids = {a["id"] for a in json.load(f)}

    errors, warnings = [], []
    seen_ids, seen_queries = set(), {}

    utterances = [
        (_normalise(u), agent_id, u)
        for agent_id, phrases in ROUTE_UTTERANCES.items()
        for u in phrases
    ]
    utterance_texts = [u[0] for u in utterances]

    for case in cases:
        cid = case.get("id", "<missing id>")

        unknown_keys = set(case) - CASE_KEYS - {"split", "kind"}
        if unknown_keys:
            errors.append(f"{cid}: unknown keys {sorted(unknown_keys)}")
        if not case.get("id") or not case.get("query"):
            errors.append(f"{cid}: needs both id and query")
            continue
        if cid in seen_ids:
            errors.append(f"{cid}: duplicate id")
        seen_ids.add(cid)

        norm = _normalise(case["query"])
        if norm in seen_queries:
            errors.append(f"{cid}: same query as {seen_queries[norm]}")
        seen_queries[norm] = cid

        if case["kind"] == "invalid":
            errors.append(f"{cid}: needs exactly one of expect / decline")
            continue
        if case["role"] not in ROLES:
            errors.append(f"{cid}: unknown role {case['role']!r}")
        if case["src"] not in SOURCES:
            errors.append(f"{cid}: unknown src {case['src']!r}")
        for tag in case["tags"]:
            if tag not in TAGS:
                errors.append(f"{cid}: unknown tag {tag!r}")

        if "expect" in case:
            if not case["expect"]:
                errors.append(f"{cid}: expect is empty — use decline instead")
            for slot in case["expect"]:
                for app_id in slot:
                    if app_id not in app_ids:
                        errors.append(f"{cid}: unknown app id {app_id!r}")
        else:
            for kind in case["decline"]:
                if kind not in DECLINE_KINDS:
                    errors.append(f"{cid}: unknown decline kind {kind!r}")

        # Leakage: a test query that is (nearly) a training utterance only
        # proves the router can look things up, not that it can generalise.
        match = process.extractOne(norm, utterance_texts, scorer=fuzz.ratio)
        if match:
            _, score, idx = match
            _, agent_id, original = utterances[idx]
            if score >= LEAK_ERROR:
                errors.append(f"{cid}: near-copy ({score:.0f}) of {agent_id} utterance {original!r}")
            elif score >= LEAK_WARN:
                warnings.append(f"{cid}: close ({score:.0f}) to {agent_id} utterance {original!r}")

    # Coverage — every app should be tested on its own, not just inside multi-intent cases
    single_counts = Counter(
        slot[0] for c in cases if c.get("kind") == "single" for slot in c["expect"]
    )
    for app_id in sorted(app_ids):
        if single_counts.get(app_id, 0) < MIN_APP_CASES:
            warnings.append(
                f"coverage: {app_id} has {single_counts.get(app_id, 0)} single-intent cases "
                f"(want ≥ {MIN_APP_CASES})"
            )

    return errors, warnings


def print_coverage(cases: list[dict]) -> None:
    def line(title, counter):
        parts = ", ".join(f"{k} {v}" for k, v in sorted(counter.items(), key=lambda kv: -kv[1]))
        print(f"  {title:<8} {parts}")

    print(f"\n  {len(cases)} cases")
    line("split",  Counter(c["split"] for c in cases))
    line("kind",   Counter(c["kind"] for c in cases))
    line("role",   Counter(c["role"] for c in cases))
    line("src",    Counter(c["src"] for c in cases))
    line("tags",   Counter(t for c in cases for t in c["tags"]))
    apps = Counter(a for c in cases if "expect" in c for slot in c["expect"] for a in set(slot))
    print(f"  apps     {len(apps)} covered; fewest cases: "
          + ", ".join(f"{a} {n}" for a, n in sorted(apps.items(), key=lambda kv: kv[1])[:5]))


if __name__ == "__main__":
    cases = load_cases()
    errors, warnings = validate(cases)
    print_coverage(cases)

    if warnings:
        print(f"\n  {len(warnings)} warning(s):")
        for w in warnings:
            print(f"    - {w}")
    if errors:
        print(f"\n  {len(errors)} error(s):")
        for e in errors:
            print(f"    - {e}")
        sys.exit(1)
    print("\n  OK — golden set is valid.\n")
