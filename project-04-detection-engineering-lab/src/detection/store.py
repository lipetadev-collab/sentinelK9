"""
store.py
--------
SQLite persistence for normalized events and detection alerts.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import Alert, Event


class DetectionStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.init_schema()

    def close(self) -> None:
        self._conn.close()

    def init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                ts TEXT NOT NULL,
                event_type TEXT NOT NULL,
                source TEXT NOT NULL,
                severity_hint TEXT NOT NULL,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                ts TEXT NOT NULL,
                rule_id TEXT NOT NULL,
                title TEXT NOT NULL,
                severity TEXT NOT NULL,
                mitre_technique TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
            CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);
            CREATE INDEX IF NOT EXISTS idx_alerts_ts ON alerts(ts);
            """
        )
        self._conn.commit()

    def save_event(self, event: Event) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO events(event_id, ts, event_type, source, severity_hint, payload)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                event.ts,
                event.event_type,
                event.source,
                event.severity_hint,
                json.dumps(event.to_dict()),
            ),
        )
        self._conn.commit()

    def save_alert(self, alert: Alert) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO alerts(
                alert_id, ts, rule_id, title, severity, mitre_technique, status, payload
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert.alert_id,
                alert.ts,
                alert.rule_id,
                alert.title,
                alert.severity,
                alert.mitre_technique,
                alert.status,
                json.dumps(alert.to_dict()),
            ),
        )
        self._conn.commit()

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT payload FROM events ORDER BY ts DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [json.loads(r["payload"]) for r in rows]

    def list_alerts(self, limit: int = 100, open_only: bool = False) -> list[dict[str, Any]]:
        if open_only:
            rows = self._conn.execute(
                "SELECT payload FROM alerts WHERE status = 'open' ORDER BY ts DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT payload FROM alerts ORDER BY ts DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(r["payload"]) for r in rows]

    def counts(self) -> dict[str, int]:
        events = self._conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]
        alerts = self._conn.execute("SELECT COUNT(*) AS c FROM alerts").fetchone()["c"]
        open_alerts = self._conn.execute(
            "SELECT COUNT(*) AS c FROM alerts WHERE status = 'open'"
        ).fetchone()["c"]
        return {
            "events": int(events),
            "alerts": int(alerts),
            "open_alerts": int(open_alerts),
        }
