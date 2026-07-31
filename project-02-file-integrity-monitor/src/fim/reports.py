"""
reports.py
----------
Reporting for FIM baselines, events, and alerts.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .database import FIMDatabase, utc_now


def build_report(db: FIMDatabase, root: str = "") -> dict[str, Any]:
    counts = db.counts()
    return {
        "tool": "SentinelK9 File Integrity Monitor",
        "generated_at": utc_now(),
        "watch_root": root,
        "counts": counts,
        "baseline": [entry.__dict__ for entry in db.list_baseline()],
        "recent_events": db.list_events(limit=200),
        "recent_alerts": db.list_alerts(limit=200),
    }


def export_json_report(report: dict[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def export_html_report(report: dict[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    alerts_rows = []
    for alert in report.get("recent_alerts", []):
        alerts_rows.append(
            "<tr>"
            f"<td>{html.escape(str(alert.get('ts', '')))}</td>"
            f"<td>{html.escape(str(alert.get('severity', '')))}</td>"
            f"<td>{html.escape(str(alert.get('event_type', '')))}</td>"
            f"<td>{html.escape(str(alert.get('path', '')))}</td>"
            f"<td>{html.escape(str(alert.get('message', '')))}</td>"
            "</tr>"
        )

    events_rows = []
    for event in report.get("recent_events", [])[:50]:
        events_rows.append(
            "<tr>"
            f"<td>{html.escape(str(event.get('ts', '')))}</td>"
            f"<td>{html.escape(str(event.get('event_type', '')))}</td>"
            f"<td>{html.escape(str(event.get('path', '')))}</td>"
            f"<td>{html.escape(str(event.get('detail', '')))}</td>"
            "</tr>"
        )

    counts = report.get("counts", {})
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>SentinelK9 FIM Report</title>
  <style>
    body {{ font-family: Segoe UI, Tahoma, sans-serif; margin: 2rem; background: #f5f7f8; color: #1c1c1c; }}
    h1, h2 {{ margin-bottom: 0.4rem; }}
    .meta {{ color: #444; margin-bottom: 1.2rem; }}
    table {{ border-collapse: collapse; width: 100%; background: white; margin-bottom: 1.5rem; }}
    th, td {{ border: 1px solid #ccc; padding: 0.45rem 0.55rem; text-align: left; vertical-align: top; }}
    th {{ background: #e7eef6; }}
    footer {{ color: #666; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>SentinelK9 File Integrity Report</h1>
  <div class="meta">
    <div><strong>Generated:</strong> {html.escape(str(report.get('generated_at', '')))}</div>
    <div><strong>Watch root:</strong> {html.escape(str(report.get('watch_root', '')))}</div>
    <div><strong>Baseline files:</strong> {counts.get('baseline_files', 0)}</div>
    <div><strong>Events:</strong> {counts.get('events', 0)}</div>
    <div><strong>Alerts:</strong> {counts.get('alerts', 0)}</div>
  </div>

  <h2>Recent alerts</h2>
  <table>
    <thead><tr><th>Time</th><th>Severity</th><th>Type</th><th>Path</th><th>Message</th></tr></thead>
    <tbody>
      {''.join(alerts_rows) if alerts_rows else '<tr><td colspan="5">No alerts</td></tr>'}
    </tbody>
  </table>

  <h2>Recent events</h2>
  <table>
    <thead><tr><th>Time</th><th>Type</th><th>Path</th><th>Detail</th></tr></thead>
    <tbody>
      {''.join(events_rows) if events_rows else '<tr><td colspan="4">No events</td></tr>'}
    </tbody>
  </table>

  <footer>Educational lab report. Protect only systems you own or are authorized to monitor.</footer>
</body>
</html>
"""
    out.write_text(page, encoding="utf-8")
    return out


def print_text_report(report: dict[str, Any]) -> None:
    counts = report.get("counts", {})
    print("=" * 60)
    print("SentinelK9 FIM Report")
    print("=" * 60)
    print(f"Generated:      {report.get('generated_at')}")
    print(f"Watch root:     {report.get('watch_root')}")
    print(f"Baseline files: {counts.get('baseline_files')}")
    print(f"Events:         {counts.get('events')}")
    print(f"Alerts:         {counts.get('alerts')}")
    print()
    print("Recent alerts:")
    alerts = report.get("recent_alerts") or []
    if not alerts:
        print("  (none)")
    for alert in alerts[:20]:
        print(
            f"  [{alert.get('severity')}] {alert.get('event_type')} "
            f"{alert.get('path')} - {alert.get('message')}"
        )
