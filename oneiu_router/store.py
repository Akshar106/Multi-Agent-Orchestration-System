"""
Request & Feedback Store
========================
SQLite (WAL mode) — safe across threads and worker processes on one host,
queryable, and replaces the JSONL/CSV files. The interface is small on purpose
so a Postgres implementation can drop in when the service runs on more than
one machine.
"""

import os
import json
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    request_id      TEXT PRIMARY KEY,
    ts              TEXT NOT NULL,
    role            TEXT NOT NULL,
    query           TEXT,
    status          TEXT NOT NULL,
    apps            TEXT NOT NULL,
    decided_by      TEXT NOT NULL,
    degraded        INTEGER NOT NULL,
    latency_ms      REAL NOT NULL,
    catalog_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    request_id  TEXT NOT NULL REFERENCES requests(request_id),
    task_index  INTEGER,
    app_id      TEXT,
    helpful     INTEGER NOT NULL,
    comment     TEXT
);
CREATE INDEX IF NOT EXISTS idx_requests_ts ON requests(ts);
CREATE INDEX IF NOT EXISTS idx_feedback_request ON feedback(request_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Store:
    def __init__(self, path: str, log_query_text: bool = True):
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.log_query_text = log_query_text
        self._lock = threading.Lock()
        self._db   = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA busy_timeout=5000")
        self._db.executescript(SCHEMA)

    def log_request(self, response, role: str, query: str) -> None:
        apps = [t.app.id for t in response.tasks if t.app]
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO requests VALUES (?,?,?,?,?,?,?,?,?,?)",
                (response.request_id, _now(), role, query if self.log_query_text else None,
                 response.status, json.dumps(apps), response.meta.decided_by,
                 int(response.meta.degraded), response.meta.latency_ms, response.meta.catalog_version),
            )

    def has_request(self, request_id: str) -> bool:
        with self._lock:
            row = self._db.execute("SELECT 1 FROM requests WHERE request_id = ?", (request_id,)).fetchone()
        return row is not None

    def add_feedback(self, request_id: str, helpful: bool, task_index: int | None = None,
                     app_id: str | None = None, comment: str | None = None) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO feedback (ts, request_id, task_index, app_id, helpful, comment) "
                "VALUES (?,?,?,?,?,?)",
                (_now(), request_id, task_index, app_id, int(helpful), comment),
            )
