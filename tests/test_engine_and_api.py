import pytest
from fastapi.testclient import TestClient

from oneiu_router.llm import LLMError, LLMUnavailable


def decision(tasks=(), status="routed", question=None, message=None):
    return {"tasks": [{"text": t, "app_id": a, "reason": "because"} for t, a in tasks],
            "status": status, "clarifying_question": question, "message": message}


# --- engine ------------------------------------------------------------------
def test_routes_each_task_with_alternatives(make_engine):
    engine, llm = make_engine(decision([("pay my tuition", "bursar_bill"),
                                        ("set up Duo on my new phone", "duo_push")]))
    r = engine.route("I need to pay my tuition and set up Duo on my new phone", "student")
    assert r.status == "routed" and r.meta.decided_by == "llm"
    assert [t.app.id for t in r.tasks] == ["bursar_bill", "duo_push"]
    assert all(t.app.id not in {a.id for a in t.alternatives} for t in r.tasks)
    assert len(llm.calls) == 1


def test_llm_down_gives_suggestions_never_a_guess(make_engine):
    engine, _ = make_engine(LLMUnavailable("breaker open"))
    r = engine.route("how much do I still owe IU for this semester", "student")
    assert r.status == "suggest" and r.meta.degraded
    assert not r.tasks and len(r.suggestions) == 3
    assert r.suggestions[0].id == "bursar_bill"


@pytest.mark.parametrize("reply", ["{not json", LLMError("timeout")])
def test_unusable_llm_answer_falls_back(make_engine, reply):
    engine, _ = make_engine(reply)
    assert engine.route("submit my housing application for fall", "student").status == "suggest"


def test_invented_or_forbidden_apps_are_dropped(make_engine):
    # Neither a made-up id nor a restricted app (not a candidate for students) is ever routed.
    engine, _ = make_engine(decision([("change a grade", "sis_administrative"),
                                      ("something", "made_up_app")]))
    r = engine.route("I need to get into the administrative SIS to change a grade", "student")
    assert r.status == "clarify"
    assert not any(t.app for t in r.tasks)


def test_part_without_an_app_is_kept_but_not_routed(make_engine):
    engine, _ = make_engine(decision([("pay my tuition", "bursar_bill"),
                                      ("appeal a parking ticket", None)]))
    r = engine.route("pay my tuition and also appeal a parking ticket", "student")
    assert r.status == "routed"
    assert [t.app.id if t.app else None for t in r.tasks] == ["bursar_bill", None]


def test_duplicate_tasks_are_merged(make_engine):
    engine, _ = make_engine(decision([("Show me how much I owe.", "bursar_bill")] * 2))
    assert len(engine.route("Show me how much I owe.", "student").tasks) == 1


@pytest.mark.parametrize("status,field", [("clarify", "clarifying_question"),
                                          ("no_app", "message"), ("out_of_scope", "message")])
def test_non_routed_outcomes(make_engine, status, field):
    engine, _ = make_engine(decision(status=status, question="What do you need?", message="Sorry."))
    r = engine.route("I need a form", "student")
    assert r.status == status and getattr(r, field)
    assert not r.tasks


@pytest.mark.parametrize("query,status", [("", "invalid"), ("x" * 600, "invalid"),
                                          ("asdfghjkl", "gibberish"), ("12345 67890", "gibberish")])
def test_input_checks_never_call_the_llm(make_engine, query, status):
    engine, llm = make_engine(decision([("x", "canvas")]))
    assert engine.route(query, "student").status == status
    assert not llm.calls


def test_short_app_names_are_not_gibberish(make_engine):
    engine, llm = make_engine(decision([("W2", "w2_tax_form")]))
    assert engine.route("W2", "staff").status == "routed"


def test_cache_answers_repeat_questions(make_engine):
    engine, llm = make_engine(decision([("pay my tuition", "bursar_bill")]))
    first  = engine.route("pay my tuition", "student")
    second = engine.route("Pay my  tuition!", "student")
    assert second.meta.decided_by == "cache" and second.tasks[0].app.id == first.tasks[0].app.id
    assert len(llm.calls) == 1


def test_fast_path_skips_the_llm_for_unambiguous_requests(make_engine, catalog):
    engine, llm = make_engine(LLMError("should not be called"), fast_path=True)
    examples = catalog.get("iu_dining_meal_plans").examples[:8]
    fast = [r for r in (engine.route(q, "student") for q in examples) if r.meta.decided_by == "fast_path"]
    assert fast, "expected at least one catalog example to take the fast path"
    assert all(r.tasks[0].app.id == "iu_dining_meal_plans" for r in fast)


def test_requests_are_logged(make_engine):
    engine, _ = make_engine(decision([("pay my tuition", "bursar_bill")]))
    r = engine.route("pay my tuition", "student")
    assert engine.store.has_request(r.request_id)


# --- API ---------------------------------------------------------------------
@pytest.fixture
def api(make_engine):
    from oneiu_router.api import app
    engine, _ = make_engine(decision([("pay my tuition", "bursar_bill")]))
    app.state.engine = engine
    with TestClient(app) as client:
        yield client
    app.state.engine = None


def test_api_route_and_feedback(api):
    r = api.post("/v1/route", json={"query": "pay my tuition", "role": "student"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "routed" and body["tasks"][0]["app"]["id"] == "bursar_bill"

    ok = api.post("/v1/feedback", json={"request_id": body["request_id"], "task_index": 0,
                                        "app_id": "bursar_bill", "helpful": True})
    assert ok.status_code == 204
    assert api.post("/v1/feedback", json={"request_id": "nope", "helpful": False}).status_code == 404


@pytest.mark.parametrize("payload", [{"query": "", "role": "student"},
                                     {"query": "pay tuition", "role": "dean"},
                                     {"role": "student"}])
def test_api_rejects_bad_input(api, payload):
    assert api.post("/v1/route", json=payload).status_code == 422


def test_api_health_and_catalog(api):
    assert api.get("/healthz").json() == {"status": "ok"}
    assert api.get("/readyz").json()["apps"] == 33
    apps = api.get("/v1/apps").json()
    assert len(apps) == 33 and all(a["summary"] for a in apps)
