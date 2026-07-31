"""Tests for service identification heuristics."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.service_id import identify_service  # noqa: E402


class TestIdentifyService(unittest.TestCase):
    def test_ssh_banner(self) -> None:
        guess = identify_service(22, "SSH-2.0-OpenSSH_9.6")
        self.assertEqual(guess.service, "ssh")
        self.assertIn("OpenSSH", guess.product_hint)
        self.assertEqual(guess.confidence, "high")

    def test_port_only_fallback(self) -> None:
        guess = identify_service(445, "")
        self.assertEqual(guess.service, "microsoft-ds")
        self.assertEqual(guess.source, "port")

    def test_http_server_header(self) -> None:
        guess = identify_service(80, "HTTP/1.1 200 OK Server: nginx/1.24.0")
        self.assertEqual(guess.service, "http")

    def test_unknown_port(self) -> None:
        guess = identify_service(31337, "")
        self.assertEqual(guess.service, "unknown")
        self.assertEqual(guess.confidence, "low")


if __name__ == "__main__":
    unittest.main()
