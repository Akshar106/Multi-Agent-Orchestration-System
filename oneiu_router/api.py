"""
One.IU Router — HTTP API
========================
Run from the repo root:
    uvicorn oneiu_router.api:app --port 8765
Interactive docs at http://127.0.0.1:8765/docs

    POST /v1/route     {"query": "...", "role": "student"}   → RouteResponse
    POST /v1/feedback  {"request_id": "...", "helpful": true, ...}
    GET  /v1/apps      the catalog (id, name, url, category, summary)
    GET  /healthz      process is alive
    GET  /readyz       catalog and models loaded; LLM breaker state
    GET  /metrics      Prometheus metrics (internal: not forwarded by the web app)
"""

import os
import time
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from . import logs, metrics
from .engine import RouterEngine
from .models import RouteRequest, RouteResponse, FeedbackRequest

logs.configure(os.getenv("ONEIU_LOG_FORMAT", "json"), os.getenv("ONEIU_LOG_LEVEL", "INFO"))
logger = logging.getLogger("oneiu_router.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the catalog, embeddings and model once per worker, before taking traffic.
    if getattr(app.state, "engine", None) is None:
        app.state.engine = RouterEngine.from_settings()
        # Warm up the embedding model so the first real request isn't slow.
        app.state.engine.retriever.retrieve("warm up", "student")
    health = app.state.engine.health()
    metrics.CATALOG.info({"version": health["catalog_version"], "apps": str(health["apps"])})
    logger.info("router ready", extra=health)
    yield


app = FastAPI(title="One.IU Router", version="2.0.0", lifespan=lifespan)


@app.middleware("http")
async def observe(request: Request, call_next):
    start, code = time.perf_counter(), 500
    try:
        response = await call_next(request)
        code = response.status_code
        return response
    finally:
        # Label by route template ("/v1/route"), never the raw path, to keep cardinality bounded.
        path = getattr(request.scope.get("route"), "path", "unmatched")
        metrics.HTTP_REQUESTS.labels(request.method, path, str(code)).inc()
        metrics.HTTP_LATENCY.labels(request.method, path).observe(time.perf_counter() - start)


def _engine(request: Request) -> RouterEngine:
    return request.app.state.engine


# Plain `def` handlers run in FastAPI's thread pool — the engine is synchronous.
@app.post("/v1/route", response_model=RouteResponse)
def route(body: RouteRequest, request: Request) -> RouteResponse:
    return _engine(request).route(body.query, body.role)


@app.post("/v1/feedback", status_code=204)
def feedback(body: FeedbackRequest, request: Request) -> None:
    store = _engine(request).store
    if store is None:
        raise HTTPException(503, "feedback storage is disabled")
    if not store.has_request(body.request_id):
        raise HTTPException(404, "unknown request_id")
    store.add_feedback(body.request_id, body.helpful, body.task_index, body.app_id, body.comment)
    metrics.FEEDBACK.labels(str(body.helpful).lower()).inc()


@app.get("/v1/apps")
def apps(request: Request) -> list[dict]:
    return [{"id": a.id, "name": a.name, "url": a.url, "category": a.category, "summary": a.summary}
            for a in _engine(request).catalog]


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz(request: Request) -> dict:
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        raise HTTPException(503, "not ready")
    return {"status": "ready", **engine.health()}


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
