"""
Metrics
=======
Prometheus metrics, served at GET /metrics. Each API container runs one process, so the
default registry is enough; running several workers per container would need
prometheus_client's multiprocess mode.

What to watch (alert rules: deploy/prometheus/alerts.yml):
  oneiu_route_requests_total       answers, by status and how they were decided
  oneiu_route_latency_seconds      end-to-end routing time
  oneiu_llm_calls_total            LLM outcomes: ok, rate_limited, timeout, ...
  oneiu_llm_breaker_open           1 while the circuit breaker is blocking LLM calls
  oneiu_feedback_total             answers to "Was this the right app?"
"""

from typing import get_args

from prometheus_client import Counter, Gauge, Histogram, Info

from .catalog import ROLES
from .models import DecidedBy, ResultStatus

LLM_OUTCOMES = ("ok", "rate_limited", "timeout", "unreachable", "busy",
                "breaker_open", "http_error", "no_content", "not_configured")

ROUTE_REQUESTS = Counter(
    "oneiu_route_requests", "Routing answers by status and how they were decided",
    ["status", "decided_by", "role"],
)
ROUTE_LATENCY = Histogram(
    "oneiu_route_latency_seconds", "End-to-end routing time", ["decided_by"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 8, 12, 20),
)

LLM_CALLS = Counter("oneiu_llm_calls", "LLM calls by outcome", ["outcome"])
LLM_LATENCY = Histogram(
    "oneiu_llm_latency_seconds", "Time for successful LLM calls, including retries",
    buckets=(0.25, 0.5, 1, 2, 3, 5, 8, 12),
)
LLM_INVALID_OUTPUT = Counter("oneiu_llm_invalid_output", "LLM answers that could not be used")
LLM_BREAKER_OPEN = Gauge("oneiu_llm_breaker_open", "1 while the LLM circuit breaker is open")

FEEDBACK = Counter("oneiu_feedback", "Answers to 'Was this the right app?'", ["helpful"])

HTTP_REQUESTS = Counter("oneiu_http_requests", "HTTP requests", ["method", "path", "code"])
HTTP_LATENCY = Histogram(
    "oneiu_http_latency_seconds", "HTTP request time", ["method", "path"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20),
)

CATALOG = Info("oneiu_catalog", "The loaded app catalog")

# Create every known label combination at zero. A series that first appears with a value
# already above zero hides those first events from rate() and increase().
for _status in get_args(ResultStatus):
    for _decided_by in get_args(DecidedBy):
        for _role in ROLES:
            ROUTE_REQUESTS.labels(_status, _decided_by, _role)
for _decided_by in get_args(DecidedBy):
    ROUTE_LATENCY.labels(_decided_by)
for _outcome in LLM_OUTCOMES:
    LLM_CALLS.labels(_outcome)
for _helpful in ("true", "false"):
    FEEDBACK.labels(_helpful)
