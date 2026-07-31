"""Storage tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from telemetry.storage import TelemetryStore  # noqa: E402


class TestStorage(unittest.TestCase):
    def test_save_latest_history_prune(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TelemetryStore(Path(tmp) / "t.db")
            for i in range(5):
                store.save_snapshot(
                    {
                        "collected_at": f"t{i}",
                        "cpu": {"percent_total": i},
                        "memory": {"virtual": {"percent": i * 2}},
                    }
                )
            self.assertEqual(store.count(), 5)
            latest = store.latest()
            self.assertEqual(latest["collected_at"], "t4")
            hist = store.history(limit=3)
            self.assertEqual(len(hist), 3)
            deleted = store.prune(keep=2)
            self.assertGreaterEqual(deleted, 1)
            self.assertEqual(store.count(), 2)
            store.close()


if __name__ == "__main__":
    unittest.main()
