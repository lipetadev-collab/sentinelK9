"""
correlation.py
--------------
Simple time-window correlation for multi-event detections.

Purpose:
    Many real detections are behavioural: "N related events within T seconds"
    rather than a single IOC hit.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Deque

from .models import Alert, Event
from .rules import Rule


def _parse_ts(ts: str) -> datetime:
    # Support trailing Z
    cleaned = ts.replace("Z", "+00:00")
    return datetime.fromisoformat(cleaned)


@dataclass
class CorrelationSpec:
    key: str
    event_type: str
    threshold: int
    window_seconds: int


def specs_from_rules(rules: list[Rule]) -> dict[str, tuple[Rule, CorrelationSpec]]:
    """
    Correlation rules use tags on the rule JSON:
      correlation_key, event_type, threshold, window_seconds
    stored via Rule fields + optional tags in description JSON.

    We encode threshold/window in rule.tags_contains-style extensions by
    reading optional attributes from a parallel dict kept on Rule via
    description metadata — simpler: pass dedicated JSON fields through
    Rule using dynamic attributes set at load time.
    """
    out: dict[str, tuple[Rule, CorrelationSpec]] = {}
    for rule in rules:
        if not rule.correlation_key:
            continue
        # Threshold/window attached as tags on the rule object if present
        threshold = int(getattr(rule, "threshold", 5))
        window = int(getattr(rule, "window_seconds", 60))
        event_type = rule.event_type or "unknown"
        out[rule.correlation_key] = (
            rule,
            CorrelationSpec(
                key=rule.correlation_key,
                event_type=event_type,
                threshold=threshold,
                window_seconds=window,
            ),
        )
    return out


class CorrelationEngine:
    """
    Keeps recent events per correlation key and emits an alert when
    threshold is reached inside the time window.
    """

    def __init__(self, rules: list[Rule]) -> None:
        self._rules = {r.rule_id: r for r in rules if r.correlation_key}
        self._specs: dict[str, CorrelationSpec] = {}
        self._rule_by_key: dict[str, Rule] = {}
        for rule in rules:
            if not rule.correlation_key:
                continue
            spec = CorrelationSpec(
                key=rule.correlation_key,
                event_type=rule.event_type or "",
                threshold=rule.threshold,
                window_seconds=rule.window_seconds,
            )
            self._specs[rule.correlation_key] = spec
            self._rule_by_key[rule.correlation_key] = rule

        self._windows: dict[str, Deque[Event]] = defaultdict(deque)

    def ingest(self, event: Event) -> list[Alert]:
        alerts: list[Alert] = []
        for key, spec in self._specs.items():
            if spec.event_type and event.event_type != spec.event_type:
                continue

            bucket = self._windows[key]
            bucket.append(event)
            self._trim(bucket, spec.window_seconds, event)

            if len(bucket) == spec.threshold:
                rule = self._rule_by_key[key]
                evidence = [e.to_dict() for e in list(bucket)]
                alerts.append(
                    Alert(
                        rule_id=rule.rule_id,
                        title=rule.title,
                        severity=rule.severity,
                        description=rule.description,
                        mitre_technique=rule.mitre_technique,
                        event_ids=[e.event_id for e in bucket],
                        evidence=evidence,
                    )
                )
        return alerts

    def _trim(self, bucket: Deque[Event], window_seconds: int, current: Event) -> None:
        now = _parse_ts(current.ts)
        while bucket:
            oldest = _parse_ts(bucket[0].ts)
            # If timestamps lack tzinfo, assume UTC
            if oldest.tzinfo is None:
                oldest = oldest.replace(tzinfo=timezone.utc)
            if now.tzinfo is None:
                now = now.replace(tzinfo=timezone.utc)
            if (now - oldest).total_seconds() > window_seconds:
                bucket.popleft()
            else:
                break
