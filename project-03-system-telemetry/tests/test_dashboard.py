"""Flask dashboard API tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from telemetry.dashboard import create_app  # noqa: E402
from telemetry.storage import TelemetryStore  # noqa: E402


class TestDashboard(unittest.TestCase):
    def test_health_and_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TelemetryStore(Path(tmp) / "t.db")
            app = create_app(store=store, live=True)
            client = app.test_client()

            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.get_json()["status"], "ok")

            snap = client.get("/api/snapshot")
            self.assertEqual(snap.status_code, 200)
            body = snap.get_json()
            self.assertIn("cpu", body)
            self.assertIn("memory", body)
            self.assertGreaterEqual(store.count(), 1)

            page = client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"SentinelK9 Telemetry", page.data)
            store.close()


if __name__ == "__main__":
    unittest.main()
