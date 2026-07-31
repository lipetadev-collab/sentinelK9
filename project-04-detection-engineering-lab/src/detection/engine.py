"""
engine.py
---------
Detection pipeline: ingest events -> atomic rules -> correlation -> alerts.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

from .correlation import CorrelationEngine
from .models import Alert, Event
from .rules import evaluate_event, load_rules
from .store import DetectionStore

logger = logging.getLogger("detection.engine")


class DetectionEngine:
    def __init__(self, rules_dir: str | Path, store: DetectionStore) -> None:
        self.rules = load_rules(rules_dir)
        self.store = store
        self.correlator = CorrelationEngine(self.rules)
        logger.info("Detection engine ready with %d rules", len(self.rules))

    def process_event(self, event: Event) -> list[Alert]:
        self.store.save_event(event)
        alerts = evaluate_event(event, self.rules)
        alerts.extend(self.correlator.ingest(event))
        for alert in alerts:
            self.store.save_alert(alert)
            logger.warning(
                "ALERT %s [%s] %s (%s)",
                alert.severity.upper(),
                alert.rule_id,
                alert.title,
                alert.mitre_technique,
            )
            print(
                f"[ALERT:{alert.severity.upper()}] {alert.title} "
                f"| rule={alert.rule_id} | mitre={alert.mitre_technique}"
            )
        return alerts

    def process_events(self, events: Iterable[Event]) -> list[Alert]:
        raised: list[Alert] = []
        for event in events:
            raised.extend(self.process_event(event))
        return raised
