"""
export_reports.py
-----------------
Export scan inventory to JSON, CSV, and HTML.

Purpose (defensive):
    Shareable, reviewable artifacts for lab notes, tickets, and baselines.
    Reports help you compare "what changed since last scan".
"""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from typing import Any


def export_json(inventory: dict[str, Any], path: str | Path) -> Path:
    """Write the full inventory dict as pretty JSON."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return out


def export_csv(inventory: dict[str, Any], path: str | Path) -> Path:
    """
    Flatten hosts/ports into CSV rows for spreadsheets.

    One row per open port (hosts with no open ports get a single empty-port row).
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "target",
        "ip",
        "alive",
        "port",
        "service",
        "product_hint",
        "confidence",
        "banner",
    ]

    rows: list[dict[str, Any]] = []
    target = inventory.get("target", "")
    for host in inventory.get("hosts", []):
        ip = host.get("ip", "")
        alive = host.get("alive", False)
        services = host.get("services", [])
        if not services:
            rows.append(
                {
                    "target": target,
                    "ip": ip,
                    "alive": alive,
                    "port": "",
                    "service": "",
                    "product_hint": "",
                    "confidence": "",
                    "banner": "",
                }
            )
            continue
        for svc in services:
            rows.append(
                {
                    "target": target,
                    "ip": ip,
                    "alive": alive,
                    "port": svc.get("port", ""),
                    "service": svc.get("service", ""),
                    "product_hint": svc.get("product_hint", ""),
                    "confidence": svc.get("confidence", ""),
                    "banner": svc.get("banner", ""),
                }
            )

    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return out


def export_html(inventory: dict[str, Any], path: str | Path) -> Path:
    """Create a simple self-contained HTML report for browser viewing."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    target = html.escape(str(inventory.get("target", "")))
    started = html.escape(str(inventory.get("started_at", "")))
    finished = html.escape(str(inventory.get("finished_at", "")))
    method = html.escape(str(inventory.get("method", "")))

    rows_html: list[str] = []
    for host in inventory.get("hosts", []):
        ip = html.escape(str(host.get("ip", "")))
        alive = "yes" if host.get("alive") else "no"
        services = host.get("services", [])
        if not services:
            rows_html.append(
                f"<tr><td>{ip}</td><td>{alive}</td><td colspan='4'><em>no open ports in scan set</em></td></tr>"
            )
            continue
        for svc in services:
            rows_html.append(
                "<tr>"
                f"<td>{ip}</td>"
                f"<td>{alive}</td>"
                f"<td>{html.escape(str(svc.get('port', '')))}</td>"
                f"<td>{html.escape(str(svc.get('service', '')))}</td>"
                f"<td>{html.escape(str(svc.get('product_hint', '')))}</td>"
                f"<td>{html.escape(str(svc.get('banner', ''))[:200])}</td>"
                "</tr>"
            )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>SentinelK9 Scan Report</title>
  <style>
    body {{ font-family: Segoe UI, Tahoma, sans-serif; margin: 2rem; background: #f7f7f4; color: #1b1b1b; }}
    h1 {{ margin-bottom: 0.2rem; }}
    .meta {{ color: #444; margin-bottom: 1.5rem; }}
    table {{ border-collapse: collapse; width: 100%; background: white; }}
    th, td {{ border: 1px solid #ccc; padding: 0.5rem 0.6rem; text-align: left; vertical-align: top; }}
    th {{ background: #e8eef5; }}
    tr:nth-child(even) {{ background: #fafafa; }}
    footer {{ margin-top: 1.5rem; color: #666; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>SentinelK9 Network Asset Report</h1>
  <div class="meta">
    <div><strong>Target:</strong> {target}</div>
    <div><strong>Method:</strong> {method}</div>
    <div><strong>Started:</strong> {started}</div>
    <div><strong>Finished:</strong> {finished}</div>
  </div>
  <table>
    <thead>
      <tr>
        <th>IP</th><th>Alive</th><th>Port</th><th>Service</th><th>Product hint</th><th>Banner</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html) if rows_html else '<tr><td colspan="6">No hosts in report.</td></tr>'}
    </tbody>
  </table>
  <footer>
    Educational lab report only. Scan only systems you own or have permission to assess.
  </footer>
</body>
</html>
"""
    out.write_text(page, encoding="utf-8")
    return out


def export_all(
    inventory: dict[str, Any],
    output_dir: str | Path,
    basename: str = "scan_report",
) -> dict[str, str]:
    """Write JSON + CSV + HTML into one directory."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": str(export_json(inventory, directory / f"{basename}.json")),
        "csv": str(export_csv(inventory, directory / f"{basename}.csv")),
        "html": str(export_html(inventory, directory / f"{basename}.html")),
    }
    return paths
