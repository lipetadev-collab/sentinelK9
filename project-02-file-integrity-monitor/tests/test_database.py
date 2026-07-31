"""Tests for SQLite FIM database."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from fim.database import FIMDatabase  # noqa: E402


class TestDatabase(unittest.TestCase):
    def test_baseline_and_alerts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = FIMDatabase(Path(tmp) / "test.db")
            db.upsert_baseline("a.txt", "abc", 3, 1)
            entry = db.get_baseline("a.txt")
            self.assertIsNotNone(entry)
            assert entry is not None
            self.assertEqual(entry.sha256, "abc")

            db.add_event("modified", "a.txt", old_hash="abc", new_hash="def")
            db.add_alert("high", "modified", "a.txt", "changed")
            counts = db.counts()
            self.assertEqual(counts["baseline_files"], 1)
            self.assertEqual(counts["events"], 1)
            self.assertEqual(counts["alerts"], 1)
            db.close()


if __name__ == "__main__":
    unittest.main()
