"""Tests for baseline build/verify."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from fim.baseline import build_baseline, verify_baseline  # noqa: E402
from fim.database import FIMDatabase  # noqa: E402


class TestBaseline(unittest.TestCase):
    def test_build_and_detect_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "watch"
            root.mkdir()
            (root / "ok.txt").write_text("hello", encoding="utf-8")

            db = FIMDatabase(Path(tmp) / "fim.db")
            result = build_baseline(root, db)
            self.assertEqual(result["files_hashed"], 1)

            check = verify_baseline(root, db)
            self.assertTrue(check["ok"])

            (root / "ok.txt").write_text("HELLO", encoding="utf-8")
            (root / "new.txt").write_text("x", encoding="utf-8")
            check2 = verify_baseline(root, db)
            self.assertFalse(check2["ok"])
            self.assertIn("ok.txt", check2["modified"])
            self.assertIn("new.txt", check2["created"])
            db.close()


if __name__ == "__main__":
    unittest.main()
