"""Collector smoke tests (local machine only)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from telemetry.collectors import (  # noqa: E402
    collect_cpu,
    collect_disk,
    collect_memory,
    collect_network_io,
    collect_os_info,
    collect_processes,
    collect_snapshot,
)


class TestCollectors(unittest.TestCase):
    def test_os_info_has_hostname(self) -> None:
        info = collect_os_info()
        self.assertTrue(info["hostname"])
        self.assertIn("system", info)

    def test_cpu_and_memory(self) -> None:
        cpu = collect_cpu(interval=0.0)
        mem = collect_memory()
        self.assertIn("percent_total", cpu)
        self.assertGreaterEqual(mem["virtual"]["total"], 1)

    def test_disk_and_net(self) -> None:
        disk = collect_disk()
        net = collect_network_io()
        self.assertIn("partitions", disk)
        self.assertIn("total", net)

    def test_processes_and_snapshot(self) -> None:
        procs = collect_processes(limit=5)
        self.assertLessEqual(len(procs), 5)
        snap = collect_snapshot(cpu_interval=0.05, process_limit=5)
        for key in ("os", "cpu", "memory", "disk", "network_io", "processes"):
            self.assertIn(key, snap)


if __name__ == "__main__":
    unittest.main()
