"""Dashboard API tests using real local collection."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from detection.dashboard import create_app  # noqa: E402
from detection.engine import DetectionEngine  # noqa: E402
from detection.ingest import collect_local_events  # noqa: E402
from detection.store import DetectionStore  # noqa: E402


class TestDashboard(unittest.TestCase):
    def test_apis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = DetectionStore(Path(tmp) / "det.db")
            DetectionEngine(ROOT / "rules", store).process_events(
                collect_local_events(process_limit=5)
            )
            app = create_app(store)
            client = app.test_client()
            self.assertEqual(client.get("/api/health").status_code, 200)
            summary = client.get("/api/summary").get_json()
            self.assertGreater(summary["events"], 0)
            self.assertEqual(client.get("/").status_code, 200)
            store.close()


if __name__ == "__main__":
    unittest.main()
