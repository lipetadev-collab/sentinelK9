"""Tests for report exporters."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.export_reports import export_all  # noqa: E402


SAMPLE = {
    "tool": "test",
    "target": "127.0.0.1/32",
    "method": "test",
    "started_at": "t0",
    "finished_at": "t1",
    "hosts": [
        {
            "ip": "127.0.0.1",
            "alive": True,
            "services": [
                {
                    "port": 135,
                    "service": "epmap",
                    "product_hint": "",
                    "confidence": "medium",
                    "banner": "",
                }
            ],
        }
    ],
}


class TestExportAll(unittest.TestCase):
    def test_writes_three_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = export_all(SAMPLE, tmp, basename="demo")
            for key in ("json", "csv", "html"):
                self.assertTrue(Path(paths[key]).is_file())

            data = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
            self.assertEqual(data["target"], "127.0.0.1/32")

            with Path(paths["csv"]).open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]["ip"], "127.0.0.1")
            self.assertEqual(rows[0]["port"], "135")

            html = Path(paths["html"]).read_text(encoding="utf-8")
            self.assertIn("127.0.0.1", html)
            self.assertIn("SentinelK9", html)


if __name__ == "__main__":
    unittest.main()
