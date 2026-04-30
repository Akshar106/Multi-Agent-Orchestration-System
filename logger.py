"""
Logger
======
Centralised logging for the One IU routing system.

Files produced:
  query_logs.jsonl   — one JSON object per line, one entry per routed query
  feedback_log.csv   — intent-level (✅/❌) and session-level (⭐ rating) feedback

Thread / process safety:
  All writes use fcntl.LOCK_EX (exclusive lock) so concurrent Streamlit
  sessions cannot interleave writes and corrupt either file.
"""

import os
import csv
import json
import uuid
import fcntl
from datetime import datetime

QUERY_LOG_FILE    = "query_logs.jsonl"
FEEDBACK_LOG_FILE = "feedback_log.csv"

FEEDBACK_FIELDS = [
    "session_id", "timestamp", "feedback_type",
    "query", "intent", "routed_agent_id",
    "was_correct", "rating", "comment",
]


# ---------------------------------------------------------------------------
# Session ID
# ---------------------------------------------------------------------------
def generate_session_id() -> str:
    """Full UUID4 — sufficient entropy for many concurrent sessions."""
    return str(uuid.uuid4()).upper()


# ---------------------------------------------------------------------------
# Query Logging  (query_logs.jsonl)
# ---------------------------------------------------------------------------
def log_query(session_id: str, query: str, user_role: str, results: list,
              latency_ms: float = 0.0, latency_breakdown: dict = None) -> None:
    """
    Appends one JSON line to query_logs.jsonl.
    Uses an exclusive file lock to prevent concurrent write corruption.
    latency_ms should be the TOTAL pipeline latency (quality + split + routing).
    latency_breakdown optionally records per-stage timings.
    """
    entry = {
        "session_id":        session_id,
        "timestamp":         datetime.now().isoformat(),
        "query":             query,
        "user_role":         user_role,
        "latency_ms":        latency_ms,
        "latency_breakdown": latency_breakdown or {},
        "intents": [
            {
                "intent":              r["intent"],
                "routed_agent_id":     r["agent"].id   if r["agent"] else None,
                "routed_agent_name":   r["agent"].name if r["agent"] else None,
                "routed_by":           r.get("routed_by", "unknown"),
                "confidence":          round(r["confidence"], 4),
                "margin":              round(r.get("margin", 0.0), 4),
                "needs_clarification": r["needs_clarification"],
            }
            for r in results
        ],
    }
    _locked_append(QUERY_LOG_FILE, json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Intent-Level Feedback  (feedback_log.csv — feedback_type = "intent")
# ---------------------------------------------------------------------------
def log_intent_feedback(session_id: str, query: str, intent: str,
                         routed_agent_id: str, was_correct: int) -> None:
    """Logs a single ✅/❌ response for one intent (was_correct: 1 or 0)."""
    _write_feedback_row(
        session_id      = session_id,
        timestamp       = datetime.now().isoformat(),
        feedback_type   = "intent",
        query           = query,
        intent          = intent,
        routed_agent_id = routed_agent_id,
        was_correct     = was_correct,
        rating          = "",
        comment         = "",
    )


# ---------------------------------------------------------------------------
# Session-Level Feedback  (feedback_log.csv — feedback_type = "session")
# ---------------------------------------------------------------------------
def log_session_feedback(session_id: str, query: str,
                          rating: int, comment: str = "") -> None:
    """Logs the overall ⭐ rating + optional comment for a query session."""
    _write_feedback_row(
        session_id      = session_id,
        timestamp       = datetime.now().isoformat(),
        feedback_type   = "session",
        query           = query,
        intent          = "",
        routed_agent_id = "",
        was_correct     = "",
        rating          = rating,
        comment         = comment,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _locked_append(path: str, line: str) -> None:
    """Append a line to a file under an exclusive lock."""
    with open(path, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(line)
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _write_feedback_row(**kwargs) -> None:
    file_exists = os.path.exists(FEEDBACK_LOG_FILE)
    with open(FEEDBACK_LOG_FILE, "a", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            writer = csv.DictWriter(f, fieldnames=FEEDBACK_FIELDS)
            if not file_exists:
                writer.writeheader()
            writer.writerow(kwargs)
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


# ---------------------------------------------------------------------------
# Loaders (used by dashboard.py)
# ---------------------------------------------------------------------------
def load_query_logs() -> list[dict]:
    """Returns all entries from query_logs.jsonl as a list of dicts."""
    if not os.path.exists(QUERY_LOG_FILE):
        return []
    entries = []
    with open(QUERY_LOG_FILE, "r") as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        try:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
    return entries


def load_feedback_logs() -> list[dict]:
    """Returns all rows from feedback_log.csv as a list of dicts."""
    if not os.path.exists(FEEDBACK_LOG_FILE):
        return []
    rows = []
    with open(FEEDBACK_LOG_FILE, "r", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        try:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
    return rows
