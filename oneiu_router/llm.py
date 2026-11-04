"""
LLM Client
==========
Calls an OpenAI-compatible chat-completions endpoint (IU ReaLLM) with:
  - one overall deadline per call, so a slow model can't stall a request
  - retries on timeouts, 429 and 5xx — only while time remains
  - a circuit breaker: after N consecutive failures, calls fail fast for a
    cool-down period instead of making every user wait for a dead endpoint
  - JSON-schema structured output, falling back to plain JSON mode if the
    server rejects the schema
"""

import time
import logging
import threading

import requests

from . import metrics

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """The LLM could not produce an answer in time."""

    def __init__(self, message: str, reason: str = "error"):
        super().__init__(message)
        self.reason = reason   # metric label: timeout, unreachable, rate_limited, ...


class LLMUnavailable(LLMError):
    """Not configured, or the circuit breaker is open."""


class CircuitBreaker:
    def __init__(self, failures: int, cooldown_s: float):
        self.threshold   = failures
        self.cooldown_s  = cooldown_s
        self._failures   = 0
        self._opened_at  = None
        self._lock       = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._opened_at is None:
                return "closed"
            if time.monotonic() - self._opened_at >= self.cooldown_s:
                return "half_open"
            return "open"

    def allow(self) -> bool:
        return self.state != "open"

    def record(self, ok: bool) -> None:
        with self._lock:
            if ok:
                self._failures, self._opened_at = 0, None
                return
            self._failures += 1
            if self._failures >= self.threshold:
                if self._opened_at is None:
                    logger.warning("LLM circuit breaker opened after %d failures", self._failures)
                self._opened_at = time.monotonic()


class LLMClient:
    RETRYABLE = {408, 409, 429, 500, 502, 503, 504}

    def __init__(self, url: str, api_key: str, model: str, deadline_s: float = 8.0,
                 reasoning_effort: str | None = "low",
                 breaker_failures: int = 3, breaker_cooldown_s: float = 30.0,
                 max_parallel: int = 4):
        self.url              = url
        self.model            = model
        self.deadline_s       = deadline_s
        self.reasoning_effort = reasoning_effort or None
        self.breaker          = CircuitBreaker(breaker_failures, breaker_cooldown_s)
        # ReaLLM caps parallel requests per API key; queue here instead of overloading it.
        # The cap is per process — with several workers, split the key's limit between them.
        self._slots           = threading.BoundedSemaphore(max_parallel)
        self._schema_ok       = True
        self._session         = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {api_key}",
                                      "Content-Type": "application/json"})
        self.configured       = bool(url and api_key and model)

    def complete_json(self, system: str, user: str, schema: dict | None = None,
                      name: str = "response") -> str:
        """Returns the model's JSON text. Raises LLMError / LLMUnavailable."""
        start = time.perf_counter()
        try:
            content = self._complete(system, user, schema, name)
        except LLMError as e:
            metrics.LLM_CALLS.labels(e.reason).inc()
            raise
        metrics.LLM_CALLS.labels("ok").inc()
        metrics.LLM_LATENCY.observe(time.perf_counter() - start)
        return content

    def _complete(self, system: str, user: str, schema: dict | None, name: str) -> str:
        if not self.configured:
            raise LLMUnavailable("LLM is not configured", "not_configured")
        if not self.breaker.allow():
            raise LLMUnavailable("LLM circuit breaker is open", "breaker_open")

        deadline = time.monotonic() + self.deadline_s
        if not self._slots.acquire(timeout=max(0.0, self.deadline_s - 1.0)):
            raise LLMError("LLM busy: no free request slot before the deadline", "busy")
        try:
            return self._call(system, user, schema, name, deadline)
        finally:
            self._slots.release()

    def _call(self, system: str, user: str, schema: dict | None, name: str, deadline: float) -> str:
        attempt = 0
        while True:
            attempt  += 1
            remaining = deadline - time.monotonic()
            if remaining <= 0.2:
                self.breaker.record(False)
                raise LLMError(f"LLM deadline of {self.deadline_s}s exceeded", "timeout")

            payload = {
                "model":       self.model,
                "messages":    [{"role": "system", "content": system},
                                {"role": "user",   "content": user}],
                "temperature": 0,
            }
            if self.reasoning_effort:
                payload["reasoning_effort"] = self.reasoning_effort
            if schema and self._schema_ok:
                payload["response_format"] = {"type": "json_schema",
                                              "json_schema": {"name": name, "strict": True, "schema": schema}}
            else:
                payload["response_format"] = {"type": "json_object"}

            # The first attempt gets ~2/3 of the budget so a stalled request still leaves room to retry.
            read_timeout = min(remaining, self.deadline_s * 0.65) if attempt == 1 else remaining
            try:
                resp = self._session.post(self.url, json=payload,
                                          timeout=(min(3.05, read_timeout), read_timeout))
            except (requests.Timeout, requests.ConnectionError) as e:
                logger.warning("LLM attempt %d failed: %s", attempt, type(e).__name__)
                if self._backoff(attempt, deadline):
                    continue
                self.breaker.record(False)
                reason = "timeout" if isinstance(e, requests.Timeout) else "unreachable"
                raise LLMError(f"LLM unreachable: {type(e).__name__}", reason) from e

            if resp.status_code == 200:
                content = self._content(resp)
                if content:
                    self.breaker.record(True)
                    return content
                logger.warning("LLM attempt %d returned no content", attempt)
                if self._backoff(attempt, deadline):
                    continue
                self.breaker.record(False)
                raise LLMError("LLM returned no content", "no_content")

            if resp.status_code == 400 and schema and self._schema_ok and "response_format" in resp.text:
                logger.warning("LLM rejected json_schema; falling back to json_object mode")
                self._schema_ok = False
                continue

            if resp.status_code == 429:
                # Busy, not broken: back off, but don't count it toward opening the breaker.
                logger.warning("LLM attempt %d: rate limited (HTTP 429)", attempt)
                if self._backoff(attempt, deadline, resp.headers.get("Retry-After"), max_attempts=4):
                    continue
                raise LLMError("LLM rate limited", "rate_limited")

            logger.warning("LLM attempt %d: HTTP %d %s", attempt, resp.status_code, resp.text[:200])
            if resp.status_code in self.RETRYABLE and self._backoff(attempt, deadline):
                continue
            self.breaker.record(False)
            raise LLMError(f"LLM HTTP {resp.status_code}", "http_error")

    @staticmethod
    def _content(resp: requests.Response) -> str | None:
        try:
            message = resp.json()["choices"][0]["message"]
        except (ValueError, KeyError, IndexError):
            return None
        # Only the final answer — reasoning_content is the model's scratchpad, never the answer.
        return (message.get("content") or "").strip() or None

    @staticmethod
    def _backoff(attempt: int, deadline: float, retry_after: str | None = None,
                 max_attempts: int = 3) -> bool:
        """Sleeps before a retry if there is time for one; honours Retry-After (capped at 2s)."""
        try:
            wait = min(float(retry_after), 2.0)
        except (TypeError, ValueError):
            wait = 0.25 * (2 ** (attempt - 1))
        if attempt >= max_attempts or time.monotonic() + wait + 0.5 >= deadline:
            return False
        time.sleep(wait)
        return True
