"""API and engine data shapes."""

from typing import Literal

from pydantic import BaseModel, Field

from .catalog import Role

ResultStatus = Literal[
    "routed",        # at least one task has an app
    "clarify",       # too vague — ask the question, show suggestions
    "suggest",       # the LLM was unavailable — closest apps, not a confident answer
    "no_app",        # an IU need no app in the catalog handles
    "out_of_scope",  # not about IU services
    "gibberish",     # unreadable
    "invalid",       # empty or too long
]
DecidedBy = Literal["llm", "fast_path", "cache", "fallback", "rules"]


class AppRef(BaseModel):
    id:   str
    name: str
    url:  str


class TaskResult(BaseModel):
    text:         str
    app:          AppRef | None = None          # None: this part of the request has no app
    reason:       str | None = None
    alternatives: list[AppRef] = []             # "not quite? try…"


class Meta(BaseModel):
    decided_by:      DecidedBy
    degraded:        bool = False               # True when the LLM could not be used
    latency_ms:      float
    timings_ms:      dict[str, float] = {}
    catalog_version: str


class RouteResponse(BaseModel):
    request_id:          str
    status:              ResultStatus
    tasks:               list[TaskResult] = []
    suggestions:         list[AppRef] = []
    message:             str | None = None
    clarifying_question: str | None = None
    meta:                Meta


class RouteRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    role:  Role


class FeedbackRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=64)
    task_index: int | None = Field(default=None, ge=0)
    app_id:     str | None = Field(default=None, max_length=64)
    helpful:    bool
    comment:    str | None = Field(default=None, max_length=1000)
