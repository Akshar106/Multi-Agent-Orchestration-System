# syntax=docker/dockerfile:1
# One.IU router API (oneiu_router/): FastAPI + the embedding model.
# No secrets are baked in — the ReaLLM settings come from the environment at runtime.
#   docker build -t oneiu-router-api .
FROM python:3.10-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TOKENIZERS_PARALLELISM=false \
    HF_HOME=/opt/hf \
    ONEIU_CACHE_DIR=/opt/oneiu-cache \
    ONEIU_DB_PATH=/data/oneiu.db

RUN useradd --system --uid 10001 --create-home --home-dir /home/oneiu oneiu
WORKDIR /app

# CPU-only PyTorch: the default Linux wheel pulls several GB of CUDA libraries. Only torch
# comes from the PyTorch index (--no-deps); everything else, including torch's own
# dependencies, comes from PyPI — the PyTorch index has mislabelled copies of some of them.
COPY requirements-api.txt .
RUN pip install --no-deps torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements-api.txt \
 && pip check

COPY oneiu_router/ oneiu_router/
COPY catalog/ catalog/

# Download the embedding model and precompute the catalog embeddings at build time, so the
# container starts quickly and never needs huggingface.co at runtime.
RUN python -c "from oneiu_router.config import Settings; \
from oneiu_router.catalog import load_catalog; \
from oneiu_router.retrieval import Embedder, HybridRetriever; \
s = Settings(); HybridRetriever(load_catalog(s.catalog_dir), Embedder(s.embedding_model), cache_dir=s.cache_dir)" \
 && mkdir -p /data \
 && chown -R oneiu /data /opt/oneiu-cache
ENV HF_HUB_OFFLINE=1

USER oneiu
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/readyz', timeout=4).status == 200 else 1)"

# One worker per container: the LLM concurrency cap (ONEIU_LLM_MAX_PARALLEL) is per process.
CMD ["uvicorn", "oneiu_router.api:app", "--host", "0.0.0.0", "--port", "8765"]
