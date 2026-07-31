"""
ingest.py
---------
Real event sources for the detection lab (no simulated attacks):
  - live local host metrics/processes (this machine)
  - FIM DB from Project 2 (real monitored folder)
  - telemetry DB from Project 3 (real snapshots)
"""

from __future__ import annotations

import json
import socket
import sqlite3
import time
from pathlib import Path

import psutil

from .models import Event, utc_now


def local_ipv4_addresses() -> list[str]:
    """Return non-loopback IPv4 addresses assigned to this host."""
    found: list[str] = []
    for _name, addrs in psutil.net_if_addrs().items():
        for addr in addrs:
            if addr.family != socket.AF_INET:
                continue
            ip = addr.address
            if ip and not ip.startswith("127."):
                found.append(ip)
    return list(dict.fromkeys(found))


def collect_local_events(process_limit: int = 40) -> list[Event]:
    """
    Collect live telemetry from this machine and convert to detection events.

    Data sources: psutil + local hostname/IPs only (no fake IOCs).
    """
    host = socket.gethostname()
    local_ips = local_ipv4_addresses()
    ip_tag = ",".join(local_ips) if local_ips else "127.0.0.1"
    ts = utc_now()
    events: list[Event] = []

    # Prime CPU counters, then sample
    psutil.cpu_percent(interval=None)
    for proc in psutil.process_iter(["cpu_percent"]):
        try:
            proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    time.sleep(0.2)
    cpu = float(psutil.cpu_percent(interval=0.3))
    mem = float(psutil.virtual_memory().percent)

    events.append(
        Event(
            event_type="metric",
            source="local_host",
            message=f"Live CPU sample on {host}",
            host=host,
            metric_name="cpu_percent",
            metric_value=cpu,
            tags={"local_ips": ip_tag, "origin": "live"},
            ts=ts,
        )
    )
    events.append(
        Event(
            event_type="metric",
            source="local_host",
            message=f"Live memory sample on {host}",
            host=host,
            metric_name="mem_percent",
            metric_value=mem,
            tags={"local_ips": ip_tag, "origin": "live"},
            ts=ts,
        )
    )

    # Disk usage per mount (as metrics)
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        events.append(
            Event(
                event_type="metric",
                source="local_host",
                message=f"Disk usage {part.mountpoint}",
                host=host,
                path=part.mountpoint,
                metric_name="disk_percent",
                metric_value=float(usage.percent),
                tags={"local_ips": ip_tag, "origin": "live", "device": part.device},
                ts=ts,
            )
        )

    # Network IO totals
    try:
        net = psutil.net_io_counters()
        events.append(
            Event(
                event_type="metric",
                source="local_host",
                message="Network bytes sent since boot",
                host=host,
                metric_name="net_bytes_sent",
                metric_value=float(net.bytes_sent),
                tags={"local_ips": ip_tag, "origin": "live"},
                ts=ts,
            )
        )
        events.append(
            Event(
                event_type="metric",
                source="local_host",
                message="Network bytes received since boot",
                host=host,
                metric_name="net_bytes_recv",
                metric_value=float(net.bytes_recv),
                tags={"local_ips": ip_tag, "origin": "live"},
                ts=ts,
            )
        )
    except Exception:
        pass

    # Live process inventory
    procs: list[dict] = []
    for proc in psutil.process_iter(
        ["pid", "name", "username", "cpu_percent", "memory_percent"]
    ):
        try:
            info = proc.info
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    procs.sort(key=lambda p: float(p.get("memory_percent") or 0.0), reverse=True)
    for info in procs[: max(1, process_limit)]:
        name = str(info.get("name") or "")
        events.append(
            Event(
                event_type="process_observed",
                source="local_host",
                message=f"Local process observed: {name}",
                host=host,
                process_name=name,
                pid=info.get("pid"),
                metric_name="memory_percent",
                metric_value=float(info.get("memory_percent") or 0.0),
                tags={"local_ips": ip_tag, "origin": "live"},
                ts=ts,
                raw={
                    "username": info.get("username"),
                    "cpu_percent": info.get("cpu_percent"),
                },
            )
        )
        # Also emit process_start-shaped events so name-based rules can match
        # real local process names (still real data — not fabricated tools).
        events.append(
            Event(
                event_type="process_start",
                source="local_host",
                message=f"Local process present: {name}",
                host=host,
                process_name=name,
                pid=info.get("pid"),
                tags={"local_ips": ip_tag, "origin": "live"},
                ts=ts,
            )
        )

    events.sort(key=lambda e: e.ts)
    return events


def ingest_fim_db(db_path: str | Path, limit: int = 200) -> list[Event]:
    """Read real alerts/events from Project 2 SQLite schema."""
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"FIM DB not found: {path}")

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    events: list[Event] = []
    try:
        try:
            rows = conn.execute(
                "SELECT ts, severity, event_type, path, message FROM alerts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            for row in rows:
                etype = (
                    f"fim_{row['event_type']}"
                    if not str(row["event_type"]).startswith("fim_")
                    else row["event_type"]
                )
                events.append(
                    Event(
                        event_type=str(etype),
                        source="fim",
                        message=row["message"] or "",
                        severity_hint=row["severity"] or "medium",
                        path=row["path"] or "",
                        ts=row["ts"] or utc_now(),
                        tags={"origin": "fim_db"},
                        raw=dict(row),
                    )
                )
        except sqlite3.Error:
            rows = conn.execute(
                "SELECT ts, event_type, path, detail, old_hash, new_hash FROM events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            for row in rows:
                events.append(
                    Event(
                        event_type=f"fim_{row['event_type']}",
                        source="fim",
                        message=row["detail"] or row["event_type"],
                        path=row["path"] or "",
                        ts=row["ts"] or utc_now(),
                        tags={"origin": "fim_db"},
                        raw=dict(row),
                    )
                )
    finally:
        conn.close()
    events.sort(key=lambda e: e.ts)
    return events


def ingest_telemetry_db(db_path: str | Path, limit: int = 50) -> list[Event]:
    """Convert Project 3 real snapshots into metric/process events."""
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"Telemetry DB not found: {path}")

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    events: list[Event] = []
    try:
        rows = conn.execute(
            "SELECT collected_at, payload FROM snapshots ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        for row in rows:
            payload = json.loads(row["payload"])
            ts = row["collected_at"] or payload.get("collected_at") or utc_now()
            cpu = float(payload.get("cpu", {}).get("percent_total") or 0.0)
            mem = float(payload.get("memory", {}).get("virtual", {}).get("percent") or 0.0)
            host = payload.get("os", {}).get("hostname", socket.gethostname())

            events.append(
                Event(
                    event_type="metric",
                    source="telemetry",
                    message="CPU percent sample",
                    host=host,
                    metric_name="cpu_percent",
                    metric_value=cpu,
                    tags={"origin": "telemetry_db"},
                    ts=ts,
                )
            )
            events.append(
                Event(
                    event_type="metric",
                    source="telemetry",
                    message="Memory percent sample",
                    host=host,
                    metric_name="mem_percent",
                    metric_value=mem,
                    tags={"origin": "telemetry_db"},
                    ts=ts,
                )
            )
            for proc in payload.get("processes", [])[:25]:
                name = str(proc.get("name") or "")
                events.append(
                    Event(
                        event_type="process_observed",
                        source="telemetry",
                        message="Process inventory sample",
                        host=host,
                        process_name=name,
                        pid=proc.get("pid"),
                        metric_name="memory_percent",
                        metric_value=float(proc.get("memory_percent") or 0.0),
                        tags={"origin": "telemetry_db"},
                        ts=ts,
                        raw=proc,
                    )
                )
                events.append(
                    Event(
                        event_type="process_start",
                        source="telemetry",
                        message=f"Process present: {name}",
                        host=host,
                        process_name=name,
                        pid=proc.get("pid"),
                        tags={"origin": "telemetry_db"},
                        ts=ts,
                    )
                )
    finally:
        conn.close()
    events.sort(key=lambda e: e.ts)
    return events
