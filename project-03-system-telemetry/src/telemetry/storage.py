"""
storage.py
----------
SQLite persistence for telemetry snapshots.

Purpose:
    Keep a short history of host metrics so the dashboard can show trends
    and you can review what the machine looked like earlier.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class TelemetryStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.init_schema()

    def close(self) -> None:
        self._conn.close()

    def init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                collected_at TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_snapshots_collected ON snapshots(collected_at)"
        )
        self._conn.commit()

    def save_snapshot(self, snapshot: dict[str, Any]) -> int:
        cur = self._conn.execute(
            "INSERT INTO snapshots(collected_at, payload) VALUES (?, ?)",
            (snapshot.get("collected_at", ""), json.dumps(snapshot)),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def latest(self) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT payload FROM snapshots ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload"])

    def history(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, collected_at, payload FROM snapshots ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        out = []
        for row in rows:
            payload = json.loads(row["payload"])
            out.append(
                {
                    "id": row["id"],
                    "collected_at": row["collected_at"],
                    "cpu_percent": payload.get("cpu", {}).get("percent_total"),
                    "mem_percent": payload.get("memory", {}).get("virtual", {}).get("percent"),
                    "payload": payload,
                }
            )
        return out

    def count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS c FROM snapshots").fetchone()
        return int(row["c"])

    def prune(self, keep: int = 500) -> int:
        """Delete older rows beyond `keep` most recent."""
        row = self._conn.execute(
            "SELECT id FROM snapshots ORDER BY id DESC LIMIT 1 OFFSET ?",
            (keep,),
        ).fetchone()
        if row is None:
            return 0
        cur = self._conn.execute("DELETE FROM snapshots WHERE id <= ?", (row["id"],))
        self._conn.commit()
        return int(cur.rowcount)
