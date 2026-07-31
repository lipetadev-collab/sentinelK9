"""
models.py
---------
Normalized event and alert structures for the detection lab.

Purpose:
    SIEM/EDR pipelines normalize heterogeneous logs into a common schema
    so rules can evaluate consistently.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Event:
    """One normalized detection-relevant event."""

    event_type: str
    source: str
    message: str
    severity_hint: str = "info"  # info|low|medium|high|critical
    host: str = "lab-host"
    path: str = ""
    process_name: str = ""
    pid: int | None = None
    metric_name: str = ""
    metric_value: float | None = None
    tags: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)
    ts: str = field(default_factory=utc_now)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Alert:
    """Detection output shown to an analyst."""

    rule_id: str
    title: str
    severity: str
    description: str
    mitre_technique: str
    event_ids: list[str]
    evidence: list[dict[str, Any]] = field(default_factory=list)
    ts: str = field(default_factory=utc_now)
    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "open"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
