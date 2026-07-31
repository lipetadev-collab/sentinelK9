"""
dashboard.py
------------
Mini SOC dashboard for detection alerts and recent events.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template_string

from .store import DetectionStore

logger = logging.getLogger("detection.dashboard")

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>SentinelK9 Detection Lab</title>
  <style>
    :root {
      --bg: #10141c;
      --panel: #171d29;
      --text: #e8edf7;
      --muted: #9aa7bd;
      --crit: #e35d6a;
      --high: #e39b4a;
      --med: #d7c35a;
      --low: #5aa2e3;
      --line: #2a3448;
    }
    body {
      margin: 0;
      font-family: "Source Sans 3", "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at top right, #243152, transparent 35%),
        var(--bg);
      color: var(--text);
    }
    header { padding: 1.4rem 1.6rem; border-bottom: 1px solid var(--line); }
    header h1 {
      margin: 0;
      font-family: "Source Serif 4", Georgia, serif;
      font-size: 1.7rem;
    }
    header p { margin: 0.35rem 0 0; color: var(--muted); }
    main { padding: 1rem 1.6rem 2rem; display:grid; gap:1rem; }
    .cards { display:grid; grid-template-columns: repeat(auto-fit,minmax(160px,1fr)); gap:0.8rem; }
    .card, .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 1rem;
    }
    .card .n { font-size: 1.8rem; font-weight: 700; }
    .muted { color: var(--muted); }
    table { width:100%; border-collapse: collapse; font-size: 0.9rem; }
    th, td { text-align:left; padding:0.45rem 0.3rem; border-bottom:1px solid var(--line); vertical-align: top; }
    th { color: var(--muted); font-weight: 600; }
    .sev { font-weight: 700; text-transform: uppercase; }
    .critical { color: var(--crit); }
    .high { color: var(--high); }
    .medium { color: var(--med); }
    .low, .info { color: var(--low); }
  </style>
</head>
<body>
  <header>
    <h1>SentinelK9 Detection Lab</h1>
    <p>Educational SOC view — alerts, MITRE mappings, and recent events</p>
  </header>
  <main>
    <section class="cards">
      <div class="card"><div class="muted">Events</div><div class="n" id="c-events">—</div></div>
      <div class="card"><div class="muted">Alerts</div><div class="n" id="c-alerts">—</div></div>
      <div class="card"><div class="muted">Open</div><div class="n" id="c-open">—</div></div>
    </section>
    <section class="panel">
      <h2>Alerts</h2>
      <table>
        <thead><tr><th>Time</th><th>Sev</th><th>Rule</th><th>Title</th><th>MITRE</th></tr></thead>
        <tbody id="alerts"></tbody>
      </table>
    </section>
    <section class="panel">
      <h2>Recent events</h2>
      <table>
        <thead><tr><th>Time</th><th>Type</th><th>Source</th><th>Message</th></tr></thead>
        <tbody id="events"></tbody>
      </table>
    </section>
  </main>
  <script>
    async function refresh() {
      const s = await (await fetch("/api/summary")).json();
      document.getElementById("c-events").textContent = s.events;
      document.getElementById("c-alerts").textContent = s.alerts;
      document.getElementById("c-open").textContent = s.open_alerts;

      const alerts = await (await fetch("/api/alerts")).json();
      document.getElementById("alerts").innerHTML = alerts.map(a => `
        <tr>
          <td>${a.ts || ""}</td>
          <td class="sev ${a.severity}">${a.severity}</td>
          <td>${a.rule_id}</td>
          <td>${a.title}</td>
          <td>${a.mitre_technique}</td>
        </tr>`).join("") || `<tr><td colspan="5">No alerts yet. Run: python -m detection collect-local</td></tr>`;

      const events = await (await fetch("/api/events")).json();
      document.getElementById("events").innerHTML = events.slice(0, 30).map(e => `
        <tr>
          <td>${e.ts || ""}</td>
          <td>${e.event_type}</td>
          <td>${e.source}</td>
          <td>${e.message}</td>
        </tr>`).join("") || `<tr><td colspan="4">No events</td></tr>`;
    }
    refresh();
    setInterval(refresh, 4000);
  </script>
</body>
</html>
"""


def create_app(store: DetectionStore) -> Flask:
    app = Flask(__name__)
    app.config["STORE"] = store

    @app.get("/")
    def index() -> str:
        return render_template_string(HTML)

    @app.get("/api/summary")
    def summary() -> Any:
        return jsonify(store.counts())

    @app.get("/api/alerts")
    def alerts() -> Any:
        return jsonify(store.list_alerts(limit=100))

    @app.get("/api/events")
    def events() -> Any:
        return jsonify(store.list_events(limit=100))

    @app.get("/api/health")
    def health() -> Any:
        return jsonify({"status": "ok", "service": "sentinelk9-detection"})

    return app


def run_dashboard(db_path: str | Path, host: str = "127.0.0.1", port: int = 8090) -> None:
    store = DetectionStore(db_path)
    app = create_app(store)
    print(f"Open http://{host}:{port}  (Ctrl+C to stop)")
    try:
        app.run(host=host, port=port, debug=False, use_reloader=False)
    finally:
        store.close()
