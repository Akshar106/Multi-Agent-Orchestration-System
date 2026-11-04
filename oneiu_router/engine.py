"""
Router Engine
=============
    message ─► input checks (empty, too long, unreadable)       → invalid / gibberish
            ─► cache (same message + role, same catalog)        → answer
            ─► retrieve candidates (role-filtered, per clause)
            ─► fast path: one clear, unambiguous match          → routed, no LLM call
            ─► decide: one LLM call with structured output
            ─► guardrails in code: app ids must be candidates and allowed for the role
            ─► answer: app + reason + alternatives per task, or a clarifying question,
               or a no-app / off-topic message

If the LLM is down or returns something unusable, the user gets the closest
apps as suggestions (status "suggest") — never a confident guess.
"""

import re
import time
import uuid
import logging
import threading
from collections import OrderedDict

from . import metrics
from .config import Settings
from .catalog import Catalog, AppCard, load_catalog
from .retrieval import HybridRetriever, Embedder, Candidate, tokenize
from .llm import LLMClient, LLMError
from .decide import SYSTEM_PROMPT, Decision, DecisionError, build_user_prompt, response_schema, parse_decision
from .models import AppRef, TaskResult, Meta, RouteResponse
from .store import Store

logger = logging.getLogger(__name__)

MESSAGES = {
    "empty":        "Please type what you need to do.",
    "too_long":     "Please keep your request under {max} characters.",
    "gibberish":    "That doesn't look like readable text. Try describing what you need, "
                    "for example \"pay my tuition bill\".",
    "out_of_scope": "One.IU can only help with Indiana University services and applications.",
    "no_app":       "That's an IU need, but none of the One.IU applications handle it. The IU office "
                    "responsible for it, or the UITS Support Center, can point you in the right direction.",
    "clarify":      "Could you tell me a bit more about what you're trying to do?",
    "suggest":      "We couldn't confirm the best match right now. These applications are the closest "
                    "to your request.",
}

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class TTLCache:
    """Small thread-safe LRU cache with expiry. Swap for Redis when running several replicas."""

    def __init__(self, size: int, ttl_s: float):
        self.size, self.ttl_s = size, ttl_s
        self._data = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            expires, value = item
            if expires < time.monotonic():
                del self._data[key]
                return None
            self._data.move_to_end(key)
            return value

    def set(self, key, value) -> None:
        if self.size <= 0:
            return
        with self._lock:
            self._data[key] = (time.monotonic() + self.ttl_s, value)
            self._data.move_to_end(key)
            while len(self._data) > self.size:
                self._data.popitem(last=False)


class RouterEngine:

    ALTERNATIVE_MIN_SCORE = 0.45   # cosine similarity an app needs to be offered as "not quite? try…"

    def __init__(self, settings: Settings, catalog: Catalog, retriever: HybridRetriever,
                 llm: LLMClient, store: Store | None = None, cache: TTLCache | None = None):
        self.settings  = settings
        self.catalog   = catalog
        self.retriever = retriever
        self.llm       = llm
        self.store     = store
        self.cache     = cache or TTLCache(settings.cache_size, settings.cache_ttl_s)
        metrics.LLM_BREAKER_OPEN.set_function(lambda: 1.0 if llm.breaker.state == "open" else 0.0)

    @classmethod
    def from_settings(cls, settings: Settings | None = None, with_store: bool = True) -> "RouterEngine":
        s         = settings or Settings()
        catalog   = load_catalog(s.catalog_dir)
        retriever = HybridRetriever(catalog, Embedder(s.embedding_model), k=s.candidates,
                                    max_candidates=s.max_candidates, cache_dir=s.cache_dir)
        llm       = LLMClient(s.llm_url, s.llm_api_key, s.llm_model, s.llm_deadline_s, s.llm_reasoning,
                              s.llm_breaker_failures, s.llm_breaker_cooldown_s, s.llm_max_parallel)
        store     = Store(s.db_path, s.log_query_text) if with_store else None
        return cls(s, catalog, retriever, llm, store)

    def health(self) -> dict:
        return {
            "catalog_version": self.catalog.version,
            "apps":            len(self.catalog),
            "llm_configured":  self.llm.configured,
            "llm_breaker":     self.llm.breaker.state,
        }

    # =====================================================================
    # MAIN ENTRY POINT
    # =====================================================================
    def route(self, query: str, role: str, request_id: str | None = None) -> RouteResponse:
        t0      = time.perf_counter()
        timings = {}
        rid     = request_id or uuid.uuid4().hex
        text    = re.sub(r"\s+", " ", _CONTROL.sub("", query or "")).strip()

        def finish(status, decided_by, tasks=(), suggestions=(), message=None,
                   clarifying_question=None, degraded=False) -> RouteResponse:
            response = RouteResponse(
                request_id=rid, status=status, tasks=list(tasks), suggestions=list(suggestions),
                message=message, clarifying_question=clarifying_question,
                meta=Meta(decided_by=decided_by, degraded=degraded,
                          latency_ms=round((time.perf_counter() - t0) * 1000, 1),
                          timings_ms=timings, catalog_version=self.catalog.version),
            )
            if self.store:
                try:
                    self.store.log_request(response, role, text)
                except Exception:
                    logger.exception("could not log request %s", rid)
            meta = response.meta
            metrics.ROUTE_REQUESTS.labels(status, decided_by, role).inc()
            metrics.ROUTE_LATENCY.labels(decided_by).observe(meta.latency_ms / 1000)
            # The query text is never logged — it lives only in the request store.
            logger.info("route", extra={
                "request_id": rid, "role": role, "status": status, "decided_by": decided_by,
                "degraded": degraded, "latency_ms": meta.latency_ms, "timings_ms": timings,
                "apps": [t.app.id for t in response.tasks if t.app], "catalog_version": meta.catalog_version,
            })
            return response

        # ── 1. Input checks ───────────────────────────────────────────────
        if not text:
            return finish("invalid", "rules", message=MESSAGES["empty"])
        if len(text) > self.settings.max_query_chars:
            return finish("invalid", "rules",
                          message=MESSAGES["too_long"].format(max=self.settings.max_query_chars))
        if not re.search(r"[A-Za-z]", text) or not self.retriever.has_known_words(text):
            return finish("gibberish", "rules", message=MESSAGES["gibberish"])

        # ── 2. Cache ──────────────────────────────────────────────────────
        cache_key = (" ".join(tokenize(text)), role, self.catalog.version)
        cached    = self.cache.get(cache_key)
        if cached:
            return finish(decided_by="cache", **cached)

        # ── 3. Retrieve ───────────────────────────────────────────────────
        t = time.perf_counter()
        candidates, clauses = self.retriever.candidates(text, role)
        timings["retrieve"] = round((time.perf_counter() - t) * 1000, 1)
        if not candidates:
            return finish("no_app", "rules", message=MESSAGES["no_app"])

        # ── 4. Fast path ──────────────────────────────────────────────────
        fast = self._fast_path(candidates, clauses)
        if fast:
            app    = self.catalog.get(fast.app_id)
            result = {"status": "routed", "tasks": [TaskResult(
                text=text, app=self._ref(app), reason=None,
                alternatives=[self._ref(self.catalog.get(c.app_id)) for c in candidates[1:3]
                              if c.dense >= self.ALTERNATIVE_MIN_SCORE],
            )]}
            self.cache.set(cache_key, result)
            return finish(decided_by="fast_path", **result)

        # ── 5. Decide (one LLM call) ──────────────────────────────────────
        ids   = [c.app_id for c in candidates]
        cards = [self.catalog.get(i) for i in ids]
        t = time.perf_counter()
        try:
            raw      = self.llm.complete_json(SYSTEM_PROMPT, build_user_prompt(text, role, cards),
                                              response_schema(ids), name="route")
            decision = parse_decision(raw, set(ids))
        except (LLMError, DecisionError) as e:
            timings["llm"] = round((time.perf_counter() - t) * 1000, 1)
            if isinstance(e, DecisionError):
                metrics.LLM_INVALID_OUTPUT.inc()
            logger.warning("decision failed, falling back to suggestions: %s", e,
                           extra={"request_id": rid, "reason": getattr(e, "reason", "invalid_output")})
            return finish("suggest", "fallback", degraded=True, message=MESSAGES["suggest"],
                          suggestions=[self._ref(c) for c in cards[:3]])
        timings["llm"] = round((time.perf_counter() - t) * 1000, 1)

        # ── 6. Guardrails + answer ────────────────────────────────────────
        t = time.perf_counter()
        result = self._apply(decision, role, cards)
        timings["finalize"] = round((time.perf_counter() - t) * 1000, 1)
        self.cache.set(cache_key, result)
        return finish(decided_by="llm", **result)

    # =====================================================================
    # HELPERS
    # =====================================================================
    @staticmethod
    def _ref(app: AppCard) -> AppRef:
        return AppRef(id=app.id, name=app.name, url=app.url)

    def _fast_path(self, candidates: list[Candidate], clauses: list[str]) -> Candidate | None:
        """
        Skip the LLM only when retrieval leaves no doubt: a single request, a very
        close match, clearly ahead of every other app, and keyword evidence agrees.
        """
        s = self.settings
        if not s.fast_path or len(clauses) > 1 or len(candidates) < 2:
            return None
        top, rest = candidates[0], candidates[1:]
        if top.dense < s.fast_min_score:
            return None
        if top.dense - max(c.dense for c in rest) < s.fast_min_margin:
            return None
        if not (top.alias or top.lexical >= max(c.lexical for c in rest)):
            return None
        return top

    def _apply(self, decision: Decision, role: str, cards: list[AppCard]) -> dict:
        tasks, seen = [], set()
        for td in decision.tasks:
            app = self.catalog.get(td.app_id) if td.app_id else None
            if app and not app.allows(role):
                # Restricted apps are never candidates for this role; this is belt and braces.
                logger.warning("model chose %s for role %s; dropped", app.id, role)
                app = None
            key = (" ".join(tokenize(td.text)), app.id if app else None)
            if key in seen or not td.text.strip():
                continue
            seen.add(key)
            tasks.append((td, app))

        routed = [(td, app) for td, app in tasks if app]
        status = "routed" if routed else ("clarify" if decision.status == "routed" else decision.status)

        if status == "routed":
            alternatives = self.retriever.retrieve_many([td.text for td, app in routed], role, k=3)
            alt_iter     = iter(alternatives)
            results = []
            for td, app in tasks:
                alts = []
                if app:
                    # Only offer alternatives that are genuinely close; an unrelated "try X" erodes trust.
                    alts = [self._ref(self.catalog.get(c.app_id)) for c in next(alt_iter)
                            if c.app_id != app.id and c.dense >= self.ALTERNATIVE_MIN_SCORE][:2]
                results.append(TaskResult(text=td.text, app=self._ref(app) if app else None,
                                          reason=(td.reason or None) if app else None,
                                          alternatives=alts))
            return {"status": "routed", "tasks": results}

        if status == "clarify":
            return {"status": "clarify",
                    "clarifying_question": decision.clarifying_question or MESSAGES["clarify"],
                    "suggestions": [self._ref(c) for c in cards[:3]]}

        return {"status": status, "message": decision.message or MESSAGES[status]}
