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
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from .engine import RouterEngine
from .models import RouteRequest, RouteResponse, FeedbackRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("oneiu_router.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the catalog, embeddings and model once per worker, before taking traffic.
    if getattr(app.state, "engine", None) is None:
        app.state.engine = RouterEngine.from_settings()
        # Warm up the embedding model so the first real request isn't slow.
        app.state.engine.retriever.retrieve("warm up", "student")
    logger.info("router ready: %s", app.state.engine.health())
    yield


app = FastAPI(title="One.IU Router", version="2.0.0", lifespan=lifespan)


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
