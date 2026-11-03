import os
import sys
import json

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from oneiu_router.config import Settings                       # noqa: E402
from oneiu_router.catalog import load_catalog                  # noqa: E402
from oneiu_router.retrieval import HybridRetriever, Embedder   # noqa: E402
from oneiu_router.llm import CircuitBreaker, LLMError          # noqa: E402
from oneiu_router.engine import RouterEngine, TTLCache         # noqa: E402
from oneiu_router.store import Store                           # noqa: E402


class FakeLLM:
    """Stands in for ReaLLM. Give it a dict (returned as JSON), a string, or an exception."""

    def __init__(self, reply=None):
        self.reply      = reply
        self.calls      = []
        self.configured = True
        self.breaker    = CircuitBreaker(3, 30)

    def complete_json(self, system, user, schema=None, name="response"):
        self.calls.append({"system": system, "user": user, "schema": schema})
        reply = self.reply(user) if callable(self.reply) else self.reply
        if isinstance(reply, Exception):
            raise reply
        if reply is None:
            raise LLMError("no reply scripted")
        return reply if isinstance(reply, str) else json.dumps(reply)


@pytest.fixture(scope="session")
def settings():
    return Settings(fast_path=False, db_path=":memory:")


@pytest.fixture(scope="session")
def catalog(settings):
    return load_catalog(settings.catalog_dir)


@pytest.fixture(scope="session")
def retriever(settings, catalog):
    return HybridRetriever(catalog, Embedder(settings.embedding_model),
                           k=settings.candidates, max_candidates=settings.max_candidates,
                           cache_dir=settings.cache_dir)


@pytest.fixture
def make_engine(settings, catalog, retriever):
    def _make(reply=None, **overrides):
        s = Settings(**{**settings.__dict__, **overrides})
        llm = FakeLLM(reply)
        engine = RouterEngine(s, catalog, retriever, llm, store=Store(":memory:"),
                              cache=TTLCache(s.cache_size, s.cache_ttl_s))
        return engine, llm
    return _make
