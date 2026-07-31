"""
Unit tests for banner_grab (mocked sockets - no real network I/O).
"""

from __future__ import annotations

import socket
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.banner_grab import (  # noqa: E402
    build_probe,
    grab_banner,
    grab_banners,
)


class TestBuildProbe(unittest.TestCase):
    def test_http_ports_get_probe(self) -> None:
        probe = build_probe("192.168.56.10", 80)
        self.assertIsNotNone(probe)
        assert probe is not None
        self.assertIn(b"HEAD / HTTP/1.0", probe)
        self.assertIn(b"Host: 192.168.56.10", probe)

    def test_ssh_port_has_no_probe(self) -> None:
        self.assertIsNone(build_probe("192.168.56.10", 22))


class TestGrabBanner(unittest.TestCase):
    @patch("discovery.banner_grab.socket.socket")
    def test_read_first_banner(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        sock.recv.return_value = b"SSH-2.0-OpenSSH_9.6\r\n"
        mock_socket_cls.return_value = sock

        result = grab_banner("192.168.56.10", 22)
        self.assertTrue(result.ok)
        self.assertEqual(result.method, "read_first")
        self.assertIn("SSH-2.0-OpenSSH_9.6", result.banner)
        sock.connect.assert_called_once_with(("192.168.56.10", 22))
        sock.sendall.assert_not_called()
        sock.close.assert_called_once()

    @patch("discovery.banner_grab.socket.socket")
    def test_http_probe_when_read_empty(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        # First recv empty, second recv after probe returns headers
        sock.recv.side_effect = [
            b"",
            b"HTTP/1.1 200 OK\r\nServer: nginx\r\n\r\n",
        ]
        mock_socket_cls.return_value = sock

        result = grab_banner("192.168.56.10", 80)
        self.assertTrue(result.ok)
        self.assertEqual(result.method, "http_probe")
        self.assertIn("Server: nginx", result.banner)
        sock.sendall.assert_called_once()

    @patch("discovery.banner_grab.socket.socket")
    def test_connect_failure(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        sock.connect.side_effect = OSError("connection refused")
        mock_socket_cls.return_value = sock

        result = grab_banner("192.168.56.10", 22)
        self.assertFalse(result.ok)
        self.assertEqual(result.method, "error")

    @patch("discovery.banner_grab.socket.socket")
    def test_read_timeout_no_probe_port(self, mock_socket_cls: MagicMock) -> None:
        sock = MagicMock()
        sock.recv.side_effect = socket.timeout
        mock_socket_cls.return_value = sock

        result = grab_banner("192.168.56.10", 22)
        self.assertFalse(result.ok)
        self.assertEqual(result.method, "none")


class TestGrabBanners(unittest.TestCase):
    @patch("discovery.banner_grab.grab_banner")
    def test_collects_successful_banners(self, mock_grab: MagicMock) -> None:
        from discovery.banner_grab import BannerResult

        mock_grab.side_effect = [
            BannerResult("10.0.0.1", 22, True, "SSH-2.0-OpenSSH", "read_first"),
            BannerResult("10.0.0.1", 23, False, "", "none", "no_banner_no_probe"),
        ]
        summary = grab_banners("10.0.0.1", [22, 23])
        self.assertEqual(summary["banner_count"], 1)
        self.assertEqual(summary["banners"][0]["port"], 22)


if __name__ == "__main__":
    unittest.main()
