"""Rule engine, correlation, and local collection tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from detection.correlation import CorrelationEngine  # noqa: E402
from detection.engine import DetectionEngine  # noqa: E402
from detection.ingest import collect_local_events, local_ipv4_addresses  # noqa: E402
from detection.models import Event  # noqa: E402
from detection.rules import evaluate_event, load_rules  # noqa: E402
from detection.store import DetectionStore  # noqa: E402


class TestRules(unittest.TestCase):
    def test_load_and_atomic_match(self) -> None:
        rules = load_rules(ROOT / "rules")
        self.assertGreaterEqual(len(rules), 5)
        # Unit fixture for rule logic only (not a shipped simulator).
        event = Event(
            event_type="process_start",
            source="local_host",
            message="test",
            process_name="mimikatz.exe",
        )
        alerts = evaluate_event(event, rules)
        self.assertTrue(any(a.rule_id == "DET-PROC-001" for a in alerts))

    def test_cpu_threshold(self) -> None:
        rules = load_rules(ROOT / "rules")
        high = Event(
            event_type="metric",
            source="local_host",
            message="cpu",
            metric_name="cpu_percent",
            metric_value=95,
        )
        low = Event(
            event_type="metric",
            source="local_host",
            message="cpu",
            metric_name="cpu_percent",
            metric_value=10,
        )
        self.assertTrue(evaluate_event(high, rules))
        self.assertFalse(evaluate_event(low, rules))


class TestCorrelation(unittest.TestCase):
    def test_fim_burst(self) -> None:
        rules = load_rules(ROOT / "rules")
        corr = CorrelationEngine(rules)
        alerts = []
        for i in range(5):
            alerts.extend(
                corr.ingest(
                    Event(
                        event_type="fim_modified",
                        source="fim",
                        message="m",
                        path=f"f{i}.txt",
                        ts=f"2026-07-29T10:00:0{i}+00:00",
                    )
                )
            )
        self.assertTrue(any(a.rule_id == "DET-FIM-001" for a in alerts))


class TestLocalCollect(unittest.TestCase):
    def test_collect_local_real_data(self) -> None:
        events = collect_local_events(process_limit=5)
        self.assertGreater(len(events), 0)
        self.assertTrue(all(e.tags.get("origin") == "live" for e in events))
        self.assertTrue(any(e.metric_name == "cpu_percent" for e in events))
        self.assertTrue(any(e.event_type == "process_observed" for e in events))

    def test_local_pipeline_stores_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = DetectionStore(Path(tmp) / "det.db")
            engine = DetectionEngine(ROOT / "rules", store)
            events = collect_local_events(process_limit=5)
            engine.process_events(events)
            counts = store.counts()
            self.assertGreater(counts["events"], 0)
            store.close()

    def test_local_ips_helper(self) -> None:
        ips = local_ipv4_addresses()
        self.assertIsInstance(ips, list)


if __name__ == "__main__":
    unittest.main()
