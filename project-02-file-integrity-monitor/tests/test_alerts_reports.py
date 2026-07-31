"""Tests for alert helper and reports."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from fim.alerts import build_alert, emit_alert  # noqa: E402
from fim.database import FIMDatabase  # noqa: E402
from fim.reports import build_report, export_html_report, export_json_report  # noqa: E402


class TestAlertsAndReports(unittest.TestCase):
    def test_emit_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = FIMDatabase(Path(tmp) / "fim.db")
            alert = build_alert("modified", "a.txt", "hash changed")
            self.assertEqual(alert.severity, "high")
            emit_alert(db, alert, also_print=False)

            report = build_report(db, root=tmp)
            self.assertEqual(report["counts"]["alerts"], 1)

            json_path = export_json_report(report, Path(tmp) / "r.json")
            html_path = export_html_report(report, Path(tmp) / "r.html")
            self.assertTrue(json_path.is_file())
            self.assertTrue(html_path.is_file())
            db.close()


if __name__ == "__main__":
    unittest.main()
