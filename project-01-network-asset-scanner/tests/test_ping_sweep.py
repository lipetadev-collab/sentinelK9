"""
Unit tests for ping_sweep.

We MOCK subprocess so tests do not send real network traffic.
That is a professional testing habit: unit tests should be fast,
deterministic, and safe.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.ping_sweep import (  # noqa: E402
    build_ping_command,
    ping_host,
    ping_sweep,
)


class TestBuildPingCommand(unittest.TestCase):
    @patch("discovery.ping_sweep.platform.system", return_value="Windows")
    def test_windows_flags(self, _mock_system: MagicMock) -> None:
        cmd = build_ping_command("192.168.56.1", timeout_ms=1000)
        self.assertEqual(cmd, ["ping", "-n", "1", "-w", "1000", "192.168.56.1"])

    @patch("discovery.ping_sweep.platform.system", return_value="Linux")
    def test_linux_flags(self, _mock_system: MagicMock) -> None:
        cmd = build_ping_command("10.0.0.1", timeout_ms=1000)
        self.assertEqual(cmd[:3], ["ping", "-c", "1"])
        self.assertIn("10.0.0.1", cmd)


class TestPingHost(unittest.TestCase):
    @patch("discovery.ping_sweep.subprocess.run")
    def test_alive_when_returncode_zero(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        result = ping_host("192.168.56.1")
        self.assertTrue(result.alive)
        self.assertEqual(result.ip, "192.168.56.1")

    @patch("discovery.ping_sweep.subprocess.run")
    def test_down_when_returncode_nonzero(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(returncode=1)
        result = ping_host("192.168.56.2")
        self.assertFalse(result.alive)


class TestPingSweep(unittest.TestCase):
    @patch("discovery.ping_sweep.ping_host")
    def test_sweep_collects_alive_hosts(self, mock_ping: MagicMock) -> None:
        # /30 has two hosts: .1 and .2
        def fake_ping(ip: str, timeout_ms: int = 1000):
            from discovery.ping_sweep import PingResult

            alive = ip.endswith(".1")
            return PingResult(ip=ip, alive=alive, detail="mock")

        mock_ping.side_effect = fake_ping
        # No callbacks => quiet (library-style) sweep
        summary = ping_sweep("192.168.56.0/30")
        self.assertEqual(summary["scanned"], 2)
        self.assertEqual(summary["alive_count"], 1)
        self.assertEqual(summary["alive"], ["192.168.56.1"])


if __name__ == "__main__":
    unittest.main()
