"""
Unit tests for port_scan.

Sockets are MOCKED so tests do not open real network connections.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.port_scan import (  # noqa: E402
    parse_ports,
    scan_host,
    scan_port,
)


class TestParsePorts(unittest.TestCase):
    def test_parses_sorted_unique(self) -> None:
        self.assertEqual(parse_ports("80,22,80,443"), [22, 80, 443])

    def test_rejects_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            parse_ports("70000")

    def test_rejects_garbage(self) -> None:
        with self.assertRaises(ValueError):
            parse_ports("22,abc")


class TestScanPort(unittest.TestCase):
    @patch("discovery.port_scan.socket.socket")
    def test_open_when_connect_ex_zero(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        sock.connect_ex.return_value = 0
        mock_socket_cls.return_value = sock

        result = scan_port("192.168.56.10", 22, timeout_s=0.5)
        self.assertTrue(result.open)
        self.assertEqual(result.port, 22)
        sock.settimeout.assert_called_once_with(0.5)
        sock.close.assert_called_once()

    @patch("discovery.port_scan.socket.socket")
    def test_closed_when_connect_ex_nonzero(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        sock.connect_ex.return_value = 10061  # common "connection refused" style code
        mock_socket_cls.return_value = sock

        result = scan_port("192.168.56.10", 23)
        self.assertFalse(result.open)

    def test_invalid_port_raises(self) -> None:
        with self.assertRaises(ValueError):
            scan_port("127.0.0.1", 0)


class TestScanHost(unittest.TestCase):
    @patch("discovery.port_scan.scan_port")
    def test_collects_open_ports(self, mock_scan_port: MagicMock) -> None:
        from discovery.port_scan import PortResult

        def fake(ip: str, port: int, timeout_s: float = 1.0) -> PortResult:
            return PortResult(ip=ip, port=port, open=(port in {22, 80}), detail="mock")

        mock_scan_port.side_effect = fake
        summary = scan_host(
            "192.168.56.10",
            ports=[22, 23, 80],
        )
        self.assertEqual(summary["open_ports"], [22, 80])
        self.assertEqual(summary["open_count"], 2)


if __name__ == "__main__":
    unittest.main()
