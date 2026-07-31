"""
Automated tests for network_range (stdlib unittest — no extra packages).

Run from project-01-network-asset-scanner/:
    python -m unittest tests.test_network_range -v

Or from src/ after adjusting PYTHONPATH; the helper below adds src/.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Make "import discovery" work when running tests from the project root.
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from discovery.network_range import (  # noqa: E402
    list_host_ips,
    parse_network,
    summarize_range,
)


class TestParseNetwork(unittest.TestCase):
    def test_valid_slash30(self) -> None:
        network = parse_network("192.168.56.0/30")
        self.assertEqual(str(network), "192.168.56.0/30")

    def test_host_bits_normalized(self) -> None:
        # 10.0.0.5/24 should become network 10.0.0.0/24
        network = parse_network("10.0.0.5/24")
        self.assertEqual(str(network), "10.0.0.0/24")

    def test_invalid_cidr_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_network("not-a-network")


class TestListHostIps(unittest.TestCase):
    def test_slash30_has_two_hosts(self) -> None:
        hosts = list_host_ips("192.168.56.0/30")
        self.assertEqual(hosts, ["192.168.56.1", "192.168.56.2"])

    def test_slash24_host_count(self) -> None:
        hosts = list_host_ips("192.168.56.0/24")
        self.assertEqual(len(hosts), 254)
        self.assertEqual(hosts[0], "192.168.56.1")
        self.assertEqual(hosts[-1], "192.168.56.254")


class TestSummarizeRange(unittest.TestCase):
    def test_summary_keys_and_counts(self) -> None:
        summary = summarize_range("192.168.56.0/30")
        self.assertEqual(summary["num_hosts"], 2)
        self.assertEqual(summary["num_addresses_total"], 4)
        self.assertEqual(summary["hosts"], ["192.168.56.1", "192.168.56.2"])


if __name__ == "__main__":
    unittest.main()
