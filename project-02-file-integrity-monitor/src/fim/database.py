"""
database.py
-----------
SQLite storage for baselines, events, and alerts.

Purpose:
    Persist FIM state so you can review history, restart the monitor,
    and produce reports without losing evidence.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class BaselineEntry:
    path: str
    sha256: str
    size_bytes: int
    mtime_ns: int
    updated_at: str


@dataclass
class EventRecord:
    id: int
    ts: str
    event_type: str  # created | modified | deleted | baseline
    path: str
    old_hash: str
    new_hash: str
    detail: str


class FIMDatabase:
    """Thin SQLite wrapper for the FIM project."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self.init_schema()

    def close(self) -> None:
        self._conn.close()

    def init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS baseline (
                path TEXT PRIMARY KEY,
                sha256 TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                mtime_ns INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                event_type TEXT NOT NULL,
                path TEXT NOT NULL,
                old_hash TEXT NOT NULL DEFAULT '',
                new_hash TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                severity TEXT NOT NULL,
                event_type TEXT NOT NULL,
                path TEXT NOT NULL,
                message TEXT NOT NULL,
                acknowledged INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
            CREATE INDEX IF NOT EXISTS idx_alerts_ts ON alerts(ts);
            """
        )
        self._conn.commit()

    # ---- baseline ----
    def upsert_baseline(
        self,
        path: str,
        sha256: str,
        size_bytes: int,
        mtime_ns: int,
        updated_at: str | None = None,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO baseline(path, sha256, size_bytes, mtime_ns, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                sha256=excluded.sha256,
                size_bytes=excluded.size_bytes,
                mtime_ns=excluded.mtime_ns,
                updated_at=excluded.updated_at
            """,
            (path, sha256, size_bytes, mtime_ns, updated_at or utc_now()),
        )
        self._conn.commit()

    def delete_baseline(self, path: str) -> None:
        self._conn.execute("DELETE FROM baseline WHERE path = ?", (path,))
        self._conn.commit()

    def get_baseline(self, path: str) -> BaselineEntry | None:
        row = self._conn.execute(
            "SELECT * FROM baseline WHERE path = ?", (path,)
        ).fetchone()
        if row is None:
            return None
        return BaselineEntry(**dict(row))

    def list_baseline(self) -> list[BaselineEntry]:
        rows = self._conn.execute(
            "SELECT * FROM baseline ORDER BY path"
        ).fetchall()
        return [BaselineEntry(**dict(r)) for r in rows]

    def clear_baseline(self) -> None:
        self._conn.execute("DELETE FROM baseline")
        self._conn.commit()

    # ---- events / alerts ----
    def add_event(
        self,
        event_type: str,
        path: str,
        old_hash: str = "",
        new_hash: str = "",
        detail: str = "",
        ts: str | None = None,
    ) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO events(ts, event_type, path, old_hash, new_hash, detail)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (ts or utc_now(), event_type, path, old_hash, new_hash, detail),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def add_alert(
        self,
        severity: str,
        event_type: str,
        path: str,
        message: str,
        ts: str | None = None,
    ) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO alerts(ts, severity, event_type, path, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (ts or utc_now(), severity, event_type, path, message),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_alerts(self, limit: int = 100, unresolved_only: bool = False) -> list[dict[str, Any]]:
        if unresolved_only:
            rows = self._conn.execute(
                "SELECT * FROM alerts WHERE acknowledged = 0 ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM alerts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def counts(self) -> dict[str, int]:
        baseline = self._conn.execute("SELECT COUNT(*) AS c FROM baseline").fetchone()["c"]
        events = self._conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]
        alerts = self._conn.execute("SELECT COUNT(*) AS c FROM alerts").fetchone()["c"]
        return {
            "baseline_files": int(baseline),
            "events": int(events),
            "alerts": int(alerts),
        }
