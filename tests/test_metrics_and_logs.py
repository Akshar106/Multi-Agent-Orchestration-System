import json
import logging

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from oneiu_router.llm import LLMClient, LLMError, LLMUnavailable
from oneiu_router.logs import JsonFormatter
from test_decide_and_llm import _Resp, _client, _ok


def value(name: str, **labels) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def decision(app_id="bursar_bill"):
    return {"tasks": [{"text": "pay my tuition", "app_id": app_id, "reason": "x"}],
            "status": "routed", "clarifying_question": None, "message": None}


# --- routing -------------------------------------------------------------------
def test_each_answer_is_counted_by_status_and_decider(make_engine):
    engine, _ = make_engine(decision())
    before = value("oneiu_route_requests_total", status="routed", decided_by="llm", role="faculty")
    engine.route("pay my tuition", "faculty")
    assert value("oneiu_route_requests_total", status="routed", decided_by="llm", role="faculty") == before + 1
    assert value("oneiu_route_latency_seconds_count", decided_by="llm") > 0


def test_fallbacks_are_visible(make_engine):
    engine, _ = make_engine(LLMUnavailable("down", "breaker_open"))
    before = value("oneiu_route_requests_total", status="suggest", decided_by="fallback", role="staff")
    engine.route("reconcile my p-card charges for this month", "staff")
    assert value("oneiu_route_requests_total", status="suggest", decided_by="fallback", role="staff") == before + 1


def test_unusable_llm_answers_are_counted(make_engine):
    engine, _ = make_engine("{not json")
    before = value("oneiu_llm_invalid_output_total")
    engine.route("submit my housing application for fall", "student")
    assert value("oneiu_llm_invalid_output_total") == before + 1


# --- LLM client ----------------------------------------------------------------
@pytest.mark.parametrize("reply,outcome", [
    (lambda *a, **kw: _ok("{}"), "ok"),
    (lambda *a, **kw: _Resp(429, {}, {"Retry-After": "0.01"}), "rate_limited"),
    (lambda *a, **kw: _Resp(401, {}), "http_error"),
])
def test_llm_outcomes_are_counted(monkeypatch, reply, outcome):
    client = _client(deadline_s=1)
    monkeypatch.setattr(client._session, "post", reply)
    before = value("oneiu_llm_calls_total", outcome=outcome)
    try:
        client.complete_json("s", "u")
    except LLMError:
        pass
    assert value("oneiu_llm_calls_total", outcome=outcome) == before + 1


def test_unconfigured_llm_is_counted():
    before = value("oneiu_llm_calls_total", outcome="not_configured")
    with pytest.raises(LLMUnavailable):
        LLMClient("", "", "").complete_json("s", "u")
    assert value("oneiu_llm_calls_total", outcome="not_configured") == before + 1


def test_breaker_gauge_follows_the_breaker(make_engine):
    engine, llm = make_engine(decision())
    assert value("oneiu_llm_breaker_open") == 0
    for _ in range(llm.breaker.threshold):
        llm.breaker.record(False)
    assert value("oneiu_llm_breaker_open") == 1


# --- API -----------------------------------------------------------------------
@pytest.fixture
def api(make_engine):
    from oneiu_router.api import app
    engine, _ = make_engine(decision())
    app.state.engine = engine
    with TestClient(app) as client:
        yield client
    app.state.engine = None


def test_metrics_endpoint_and_http_labels(api):
    body = api.post("/v1/route", json={"query": "pay my tuition", "role": "student"}).json()
    api.post("/v1/feedback", json={"request_id": body["request_id"], "helpful": False})
    api.get("/v1/does-not-exist")

    text = api.get("/metrics").text
    assert 'oneiu_route_requests_total{decided_by="llm",role="student",status="routed"}' in text
    assert 'oneiu_feedback_total{helpful="false"}' in text
    assert 'oneiu_catalog_info{apps="33"' in text
    # Raw paths never become labels; unknown paths share one label.
    assert 'path="/v1/route"' in text and 'path="unmatched"' in text
    assert "does-not-exist" not in text


# --- logs ----------------------------------------------------------------------
def test_json_log_lines_carry_extra_fields():
    record = logging.LogRecord("oneiu", logging.INFO, __file__, 1, "route", None, None)
    record.request_id, record.latency_ms = "abc", 12.5
    line = json.loads(JsonFormatter().format(record))
    assert line["msg"] == "route" and line["request_id"] == "abc" and line["latency_ms"] == 12.5
    assert line["level"] == "INFO" and "ts" in line


def test_route_log_never_contains_the_query(make_engine, caplog):
    engine, _ = make_engine(decision())
    secret = "pay my tuition for student 0001234567"
    with caplog.at_level(logging.INFO, logger="oneiu_router.engine"):
        engine.route(secret, "student")
    route_logs = [r for r in caplog.records if r.getMessage() == "route"]
    assert route_logs and route_logs[-1].status == "routed"
    assert all(secret not in JsonFormatter().format(r) for r in caplog.records)
