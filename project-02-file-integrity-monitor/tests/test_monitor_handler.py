"""Direct handler tests (no long-running observer)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from fim.database import FIMDatabase  # noqa: E402
from fim.monitor import IntegrityEventHandler  # noqa: E402


class TestHandler(unittest.TestCase):
    def test_create_modify_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "watch"
            root.mkdir()
            db = FIMDatabase(Path(tmp) / "fim.db")
            handler = IntegrityEventHandler(root, db, debounce_s=0)

            f = root / "x.txt"
            f.write_text("one", encoding="utf-8")
            handler._handle_created("x.txt", f)
            self.assertIsNotNone(db.get_baseline("x.txt"))
            self.assertEqual(db.counts()["alerts"], 1)

            f.write_text("two", encoding="utf-8")
            handler._handle_modified("x.txt", f)
            self.assertEqual(db.counts()["alerts"], 2)

            handler._handle_deleted("x.txt")
            self.assertIsNone(db.get_baseline("x.txt"))
            self.assertEqual(db.counts()["alerts"], 3)
            db.close()


if __name__ == "__main__":
    unittest.main()
