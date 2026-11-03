"""
Settings
========
Everything tunable lives here and can be overridden with environment variables
(or the project's .env file), so deployments change behaviour without code edits.
"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Settings:
    # --- Catalog & retrieval -------------------------------------------------
    catalog_dir:      str   = field(default_factory=lambda: _env("ONEIU_CATALOG_DIR", os.path.join(ROOT, "catalog", "apps")))
    embedding_model:  str   = field(default_factory=lambda: _env("ONEIU_EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
    cache_dir:        str   = field(default_factory=lambda: _env("ONEIU_CACHE_DIR", os.path.join(ROOT, ".cache", "oneiu")))
    candidates:       int   = field(default_factory=lambda: int(_env("ONEIU_CANDIDATES", "8")))
    max_candidates:   int   = field(default_factory=lambda: int(_env("ONEIU_MAX_CANDIDATES", "16")))
    max_query_chars:  int   = field(default_factory=lambda: int(_env("ONEIU_MAX_QUERY_CHARS", "500")))

    # --- Fast path: route without the LLM when retrieval is unambiguous ------
    fast_path:        bool  = field(default_factory=lambda: _env_bool("ONEIU_FAST_PATH", True))
    fast_min_score:   float = field(default_factory=lambda: float(_env("ONEIU_FAST_MIN_SCORE", "0.80")))
    fast_min_margin:  float = field(default_factory=lambda: float(_env("ONEIU_FAST_MIN_MARGIN", "0.12")))

    # --- LLM (OpenAI-compatible chat completions, e.g. IU ReaLLM) -------------
    llm_url:          str   = field(default_factory=lambda: _env("REALLM_URL", ""))
    llm_api_key:      str   = field(default_factory=lambda: _env("REALLM_API_KEY", ""))
    llm_model:        str   = field(default_factory=lambda: _env("REALLM_MODEL_NAME", ""))
    llm_deadline_s:   float = field(default_factory=lambda: float(_env("ONEIU_LLM_DEADLINE_S", "8")))
    llm_reasoning:    str   = field(default_factory=lambda: _env("ONEIU_LLM_REASONING_EFFORT", "low"))
    llm_breaker_failures: int   = field(default_factory=lambda: int(_env("ONEIU_LLM_BREAKER_FAILURES", "3")))
    llm_breaker_cooldown_s: float = field(default_factory=lambda: float(_env("ONEIU_LLM_BREAKER_COOLDOWN_S", "30")))
    # ReaLLM allows 4 parallel requests per API key. Per process: with N workers, use 4 / N.
    llm_max_parallel: int   = field(default_factory=lambda: int(_env("ONEIU_LLM_MAX_PARALLEL", "4")))

    # --- Cache & storage -----------------------------------------------------
    cache_ttl_s:      float = field(default_factory=lambda: float(_env("ONEIU_CACHE_TTL_S", "3600")))
    cache_size:       int   = field(default_factory=lambda: int(_env("ONEIU_CACHE_SIZE", "2048")))
    db_path:          str   = field(default_factory=lambda: _env("ONEIU_DB_PATH", os.path.join(ROOT, "data", "oneiu.db")))
    log_query_text:   bool  = field(default_factory=lambda: _env_bool("ONEIU_LOG_QUERY_TEXT", True))
