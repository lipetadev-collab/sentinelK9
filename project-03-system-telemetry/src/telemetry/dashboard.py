"""
dashboard.py
------------
Local Flask dashboard for telemetry snapshots.

Purpose:
    Give a simple browser view of host health — the same idea as
    lightweight local observability UIs (not a full Grafana stack).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template_string

from .collectors import collect_snapshot
from .storage import TelemetryStore

logger = logging.getLogger("telemetry.dashboard")

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>SentinelK9 Telemetry</title>
  <style>
    :root {
      --bg: #0f1714;
      --panel: #18241f;
      --text: #e7f0ea;
      --muted: #9bb0a4;
      --accent: #3d9a6a;
      --warn: #d2a84a;
      --line: #2a3b33;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at top left, #1b3027, transparent 40%),
        var(--bg);
      color: var(--text);
      min-height: 100vh;
    }
    header {
      padding: 1.4rem 1.6rem 0.6rem;
      border-bottom: 1px solid var(--line);
    }
    header h1 {
      margin: 0;
      font-family: "IBM Plex Serif", Georgia, serif;
      font-weight: 600;
      letter-spacing: 0.02em;
      font-size: 1.7rem;
    }
    header p { margin: 0.35rem 0 0; color: var(--muted); }
    main {
      display: grid;
      gap: 1rem;
      padding: 1rem 1.6rem 2rem;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    }
    .panel {
      background: color-mix(in srgb, var(--panel) 92%, black);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 1rem;
    }
    .panel h2 {
      margin: 0 0 0.6rem;
      font-size: 0.95rem;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }
    .metric {
      font-size: 2rem;
      font-weight: 600;
      color: var(--accent);
    }
    .sub { color: var(--muted); font-size: 0.9rem; margin-top: 0.25rem; }
    table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
    th, td { text-align: left; padding: 0.35rem 0.25rem; border-bottom: 1px solid var(--line); }
    th { color: var(--muted); font-weight: 500; }
    .wide { grid-column: 1 / -1; }
    .bar {
      height: 8px;
      background: #24352d;
      border-radius: 999px;
      overflow: hidden;
      margin-top: 0.55rem;
    }
    .bar > span {
      display: block;
      height: 100%;
      background: linear-gradient(90deg, var(--accent), var(--warn));
    }
    footer {
      padding: 0 1.6rem 1.5rem;
      color: var(--muted);
      font-size: 0.85rem;
    }
  </style>
</head>
<body>
  <header>
    <h1>SentinelK9 Telemetry</h1>
    <p id="meta">Loading snapshot…</p>
  </header>
  <main>
    <section class="panel">
      <h2>CPU</h2>
      <div class="metric" id="cpu">—</div>
      <div class="bar"><span id="cpu-bar" style="width:0%"></span></div>
      <div class="sub" id="cpu-sub"></div>
    </section>
    <section class="panel">
      <h2>Memory</h2>
      <div class="metric" id="mem">—</div>
      <div class="bar"><span id="mem-bar" style="width:0%"></span></div>
      <div class="sub" id="mem-sub"></div>
    </section>
    <section class="panel">
      <h2>Host</h2>
      <div class="metric" id="host" style="font-size:1.25rem">—</div>
      <div class="sub" id="os-sub"></div>
    </section>
    <section class="panel wide">
      <h2>Disks</h2>
      <div id="disks"></div>
    </section>
    <section class="panel wide">
      <h2>Top processes (by memory)</h2>
      <table>
        <thead>
          <tr><th>PID</th><th>Name</th><th>User</th><th>CPU%</th><th>MEM%</th></tr>
        </thead>
        <tbody id="procs"></tbody>
      </table>
    </section>
    <section class="panel wide">
      <h2>Network I/O (since boot)</h2>
      <div class="sub" id="netio"></div>
    </section>
  </main>
  <footer>
    Educational local dashboard. Data is collected from this machine only.
    Auto-refreshes every 5 seconds.
  </footer>
  <script>
    function fmtBytes(n) {
      if (n == null) return "—";
      const units = ["B","KB","MB","GB","TB"];
      let i = 0; let v = Number(n);
      while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
      return v.toFixed(1) + " " + units[i];
    }

    async function refresh() {
      const res = await fetch("/api/snapshot");
      const data = await res.json();
      document.getElementById("meta").textContent =
        `Collected ${data.collected_at} · ${data.os.hostname}`;

      const cpu = data.cpu.percent_total ?? 0;
      document.getElementById("cpu").textContent = cpu.toFixed(1) + "%";
      document.getElementById("cpu-bar").style.width = Math.min(cpu, 100) + "%";
      document.getElementById("cpu-sub").textContent =
        `${data.cpu.logical_count || "?"} logical CPUs`;

      const mem = data.memory.virtual.percent ?? 0;
      document.getElementById("mem").textContent = mem.toFixed(1) + "%";
      document.getElementById("mem-bar").style.width = Math.min(mem, 100) + "%";
      document.getElementById("mem-sub").textContent =
        `${fmtBytes(data.memory.virtual.used)} / ${fmtBytes(data.memory.virtual.total)}`;

      document.getElementById("host").textContent = data.os.hostname;
      document.getElementById("os-sub").textContent =
        `${data.os.system} ${data.os.release} · ${data.os.machine}`;

      const disks = (data.disk.partitions || []).map(p => {
        const u = p.usage || {};
        const pct = (typeof u.percent === "number") ? u.percent.toFixed(1) : (u.percent ?? "?");
        return `<div style="margin-bottom:0.6rem">
          <strong>${p.mountpoint}</strong> (${p.fstype || "unknown"}) —
          ${pct}% · ${fmtBytes(u.used)} / ${fmtBytes(u.total)}
          <div class="bar"><span style="width:${Math.min(u.percent || 0, 100)}%"></span></div>
        </div>`;
      }).join("");
      document.getElementById("disks").innerHTML = disks || "No disk data";

      const rows = (data.processes || []).slice(0, 15).map(p =>
        `<tr>
          <td>${p.pid}</td><td>${p.name}</td><td>${p.username || ""}</td>
          <td>${(p.cpu_percent || 0).toFixed(1)}</td>
          <td>${(p.memory_percent || 0).toFixed(1)}</td>
        </tr>`
      ).join("");
      document.getElementById("procs").innerHTML = rows || "<tr><td colspan=5>None</td></tr>";

      const n = data.network_io.total || {};
      document.getElementById("netio").textContent =
        `Sent ${fmtBytes(n.bytes_sent)} · Recv ${fmtBytes(n.bytes_recv)} · ` +
        `Packets out ${n.packets_sent || 0} / in ${n.packets_recv || 0}`;
    }

    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""


def create_app(
    store: TelemetryStore | None = None,
    live: bool = True,
) -> Flask:
    """
    Factory for the Flask app.

    live=True: each /api/snapshot collects fresh metrics (and optionally stores).
    """
    app = Flask(__name__)
    app.config["TELEMETRY_STORE"] = store
    app.config["TELEMETRY_LIVE"] = live

    @app.get("/")
    def index() -> str:
        return render_template_string(DASHBOARD_HTML)

    @app.get("/api/snapshot")
    def api_snapshot() -> Any:
        if app.config["TELEMETRY_LIVE"]:
            snap = collect_snapshot()
            db: TelemetryStore | None = app.config["TELEMETRY_STORE"]
            if db is not None:
                db.save_snapshot(snap)
                db.prune(keep=500)
            return jsonify(snap)

        db = app.config["TELEMETRY_STORE"]
        if db is None:
            return jsonify({"error": "no store configured"}), 500
        latest = db.latest()
        if latest is None:
            snap = collect_snapshot()
            db.save_snapshot(snap)
            return jsonify(snap)
        return jsonify(latest)

    @app.get("/api/history")
    def api_history() -> Any:
        db: TelemetryStore | None = app.config["TELEMETRY_STORE"]
        if db is None:
            return jsonify([])
        # Omit full payload for lighter history API
        hist = db.history(limit=60)
        return jsonify(
            [
                {
                    "id": h["id"],
                    "collected_at": h["collected_at"],
                    "cpu_percent": h["cpu_percent"],
                    "mem_percent": h["mem_percent"],
                }
                for h in hist
            ]
        )

    @app.get("/api/health")
    def health() -> Any:
        return jsonify({"status": "ok", "service": "sentinelk9-telemetry"})

    return app


def run_dashboard(
    host: str = "127.0.0.1",
    port: int = 8080,
    db_path: str | Path = "telemetry.db",
) -> None:
    store = TelemetryStore(db_path)
    app = create_app(store=store, live=True)
    logger.info("Dashboard on http://%s:%s (Ctrl+C to stop)", host, port)
    print(f"Open http://{host}:{port}  (Ctrl+C to stop)")
    try:
        app.run(host=host, port=port, debug=False, use_reloader=False)
    finally:
        store.close()
