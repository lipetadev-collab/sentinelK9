"""Tests for pipeline orchestration (mocked probes)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.pipeline import run_scan  # noqa: E402
from discovery.ping_sweep import PingResult  # noqa: E402
from discovery.port_scan import PortResult  # noqa: E402
from discovery.banner_grab import BannerResult  # noqa: E402


class TestRunScan(unittest.TestCase):
    @patch("discovery.pipeline.grab_banner")
    @patch("discovery.pipeline.scan_port")
    @patch("discovery.pipeline.ping_host")
    def test_pipeline_builds_inventory(
        self,
        mock_ping: MagicMock,
        mock_scan_port: MagicMock,
        mock_banner: MagicMock,
    ) -> None:
        mock_ping.return_value = PingResult(ip="192.168.56.1", alive=True)
        mock_scan_port.side_effect = lambda ip, port, timeout_s=1.0: PortResult(
            ip=ip,
            port=port,
            open=(port == 22),
        )
        mock_banner.return_value = BannerResult(
            ip="192.168.56.1",
            port=22,
            ok=True,
            banner="SSH-2.0-OpenSSH_9.6",
            method="read_first",
        )

        inventory = run_scan(
            "192.168.56.0/30",
            ports=[22, 80],
            progress=False,
        )

        self.assertEqual(inventory["summary"]["candidates"], 2)
        alive_hosts = [h for h in inventory["hosts"] if h["alive"]]
        self.assertEqual(len(alive_hosts), 2)
        services = alive_hosts[0]["services"]
        self.assertEqual(services[0]["port"], 22)
        self.assertEqual(services[0]["service"], "ssh")


if __name__ == "__main__":
    unittest.main()
