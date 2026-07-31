"""
alerts.py
---------
Alert generation for FIM events.

Purpose:
    Translate raw filesystem changes into operator-facing warnings.
    In real SOCs, similar alerts feed SIEM/EDR consoles.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .database import FIMDatabase

logger = logging.getLogger("fim.alerts")


SEVERITY_BY_EVENT = {
    "created": "medium",
    "modified": "high",
    "deleted": "high",
}


@dataclass
class Alert:
    severity: str
    event_type: str
    path: str
    message: str


def build_alert(event_type: str, path: str, detail: str = "") -> Alert:
    severity = SEVERITY_BY_EVENT.get(event_type, "low")
    message = f"{event_type.upper()} detected: {path}"
    if detail:
        message = f"{message} ({detail})"
    return Alert(
        severity=severity,
        event_type=event_type,
        path=path,
        message=message,
    )


def emit_alert(db: FIMDatabase, alert: Alert, also_print: bool = True) -> int:
    """
    Persist alert and optionally print to console.

    Returns SQLite alert id.
    """
    alert_id = db.add_alert(
        severity=alert.severity,
        event_type=alert.event_type,
        path=alert.path,
        message=alert.message,
    )
    logger.warning("[%s] %s", alert.severity.upper(), alert.message)
    if also_print:
        print(f"[ALERT:{alert.severity.upper()}] {alert.message}")
    return alert_id
