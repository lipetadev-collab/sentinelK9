"""
rules.py
--------
Detection rule loading and evaluation.

Purpose:
    Detection engineering encodes analyst hypotheses as testable rules.
    Each rule maps observations -> alert with severity and MITRE context.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import Alert, Event

logger = logging.getLogger("detection.rules")


@dataclass
class Rule:
    rule_id: str
    title: str
    description: str
    severity: str
    mitre_technique: str
    # Simple match conditions
    event_type: str | None = None
    source: str | None = None
    process_name_contains: list[str] | None = None
    path_contains: list[str] | None = None
    metric_name: str | None = None
    metric_gte: float | None = None
    tags_contains: dict[str, str] | None = None
    # Correlation settings (optional)
    correlation_key: str | None = None
    threshold: int = 5
    window_seconds: int = 60
    enabled: bool = True

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Rule":
        return cls(
            rule_id=data["rule_id"],
            title=data["title"],
            description=data.get("description", ""),
            severity=data.get("severity", "medium"),
            mitre_technique=data.get("mitre_technique", "n/a"),
            event_type=data.get("event_type"),
            source=data.get("source"),
            process_name_contains=data.get("process_name_contains"),
            path_contains=data.get("path_contains"),
            metric_name=data.get("metric_name"),
            metric_gte=data.get("metric_gte"),
            tags_contains=data.get("tags_contains"),
            correlation_key=data.get("correlation_key"),
            threshold=int(data.get("threshold", 5)),
            window_seconds=int(data.get("window_seconds", 60)),
            enabled=bool(data.get("enabled", True)),
        )


def load_rules(rules_dir: str | Path) -> list[Rule]:
    root = Path(rules_dir)
    if not root.is_dir():
        raise ValueError(f"Rules directory not found: {root}")

    rules: list[Rule] = []
    for path in sorted(root.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            for item in data:
                rules.append(Rule.from_dict(item))
        else:
            rules.append(Rule.from_dict(data))
        logger.info("Loaded rules from %s", path.name)
    return [r for r in rules if r.enabled]


def _match_rule(rule: Rule, event: Event) -> bool:
    if rule.correlation_key:
        # Correlation rules are handled by the correlator, not per-event match
        return False
    if rule.event_type and event.event_type != rule.event_type:
        return False
    if rule.source and event.source != rule.source:
        return False
    if rule.process_name_contains:
        name = (event.process_name or "").lower()
        if not any(token.lower() in name for token in rule.process_name_contains):
            return False
    if rule.path_contains:
        path = (event.path or "").lower()
        if not any(token.lower() in path for token in rule.path_contains):
            return False
    if rule.metric_name:
        if event.metric_name != rule.metric_name:
            return False
        if rule.metric_gte is not None:
            if event.metric_value is None or event.metric_value < rule.metric_gte:
                return False
    if rule.tags_contains:
        for key, value in rule.tags_contains.items():
            if event.tags.get(key) != value:
                return False
    return True


def evaluate_event(event: Event, rules: list[Rule]) -> list[Alert]:
    """Evaluate atomic (single-event) rules."""
    alerts: list[Alert] = []
    for rule in rules:
        if rule.correlation_key:
            continue
        if _match_rule(rule, event):
            alerts.append(
                Alert(
                    rule_id=rule.rule_id,
                    title=rule.title,
                    severity=rule.severity,
                    description=rule.description,
                    mitre_technique=rule.mitre_technique,
                    event_ids=[event.event_id],
                    evidence=[event.to_dict()],
                )
            )
    return alerts
