"""Thin adapters around existing SentinelK9 backends."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .paths import ensure_backend_imports, load_settings

ensure_backend_imports()


def run_network_scan(
    target: str,
    ports: list[int] | None = None,
    skip_ping: bool = False,
    grab_banners: bool = True,
    workers: int = 8,
    progress: bool = False,
) -> dict[str, Any]:
    from discovery.pipeline import run_scan

    return run_scan(
        target=target,
        ports=ports,
        skip_ping=skip_ping,
        grab_banners=grab_banners,
        workers=max(1, workers),
        progress=progress,
    )


def export_scan_reports(inventory: dict[str, Any], output_dir: str, basename: str = "scan_report") -> dict[str, str]:
    from discovery.export_reports import export_all

    return export_all(inventory, output_dir, basename=basename)


def parse_ports(text: str | None) -> list[int] | None:
    if not text or not text.strip():
        return None
    from discovery.port_scan import parse_ports as _parse

    return _parse(text)


def fim_init(watch_dir: str, db_path: str) -> dict[str, Any]:
    from fim.baseline import build_baseline
    from fim.database import FIMDatabase

    db = FIMDatabase(db_path)
    try:
        return build_baseline(watch_dir, db, replace=True)
    finally:
        db.close()


def fim_verify(watch_dir: str, db_path: str) -> dict[str, Any]:
    from fim.baseline import verify_baseline
    from fim.database import FIMDatabase

    db = FIMDatabase(db_path)
    try:
        return verify_baseline(watch_dir, db, raise_alerts=True)
    finally:
        db.close()


def fim_events(db_path: str, limit: int = 200) -> list[dict[str, Any]]:
    from fim.database import FIMDatabase

    db = FIMDatabase(db_path)
    try:
        return db.list_events(limit=limit)
    finally:
        db.close()


def fim_alerts(db_path: str, limit: int = 200) -> list[dict[str, Any]]:
    from fim.database import FIMDatabase

    db = FIMDatabase(db_path)
    try:
        return db.list_alerts(limit=limit)
    finally:
        db.close()


def fim_counts(db_path: str) -> dict[str, int]:
    from fim.database import FIMDatabase

    if not Path(db_path).is_file():
        return {"baseline_files": 0, "events": 0, "alerts": 0}
    db = FIMDatabase(db_path)
    try:
        return db.counts()
    finally:
        db.close()


def fim_export_reports(db_path: str, watch_dir: str, reports_dir: str) -> dict[str, str]:
    from fim.database import FIMDatabase
    from fim.reports import build_report, export_html_report, export_json_report

    db = FIMDatabase(db_path)
    try:
        report = build_report(db, root=watch_dir)
    finally:
        db.close()
    out = Path(reports_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = export_json_report(report, out / "fim_gui.json")
    html_path = export_html_report(report, out / "fim_gui.html")
    return {"json": str(json_path), "html": str(html_path)}


class FimMonitorSession:
    """Holds a live watchdog observer without changing fim.monitor API."""

    def __init__(self) -> None:
        self.observer = None
        self.db = None
        self.watch_dir: str | None = None

    @property
    def running(self) -> bool:
        return self.observer is not None and self.observer.is_alive()

    def start(self, watch_dir: str, db_path: str, init_baseline: bool = False) -> None:
        from fim.baseline import build_baseline
        from fim.database import FIMDatabase
        from fim.monitor import start_monitor

        if self.running:
            raise RuntimeError("Monitor already running")

        self.db = FIMDatabase(db_path)
        if init_baseline or not self.db.list_baseline():
            build_baseline(watch_dir, self.db, replace=True)
        self.observer = start_monitor(watch_dir, self.db)
        self.watch_dir = watch_dir

    def stop(self) -> None:
        if self.observer is not None:
            self.observer.stop()
            self.observer.join(timeout=5)
            self.observer = None
        if self.db is not None:
            self.db.close()
            self.db = None
        self.watch_dir = None


def collect_telemetry_snapshot(process_limit: int = 15) -> dict[str, Any]:
    from telemetry.collectors import collect_snapshot

    return collect_snapshot(process_limit=process_limit)


def save_telemetry_snapshot(snapshot: dict[str, Any], db_path: str) -> int:
    from telemetry.storage import TelemetryStore

    store = TelemetryStore(db_path)
    try:
        row_id = store.save_snapshot(snapshot)
        store.prune(keep=500)
        return row_id
    finally:
        store.close()


def detection_collect_local(db_path: str, rules_dir: str, process_limit: int = 25) -> dict[str, Any]:
    from detection.engine import DetectionEngine
    from detection.ingest import collect_local_events, local_ipv4_addresses
    from detection.store import DetectionStore

    store = DetectionStore(db_path)
    try:
        engine = DetectionEngine(rules_dir, store)
        events = collect_local_events(process_limit=process_limit)
        alerts = engine.process_events(events)
        return {
            "events": len(events),
            "alerts_raised": len(alerts),
            "counts": store.counts(),
            "local_ips": local_ipv4_addresses(),
            "alert_rows": [a.to_dict() for a in alerts],
        }
    finally:
        store.close()


def detection_summary(db_path: str) -> dict[str, Any]:
    from detection.store import DetectionStore

    if not Path(db_path).is_file():
        return {"counts": {"events": 0, "alerts": 0, "open_alerts": 0}, "alerts": [], "events": []}
    store = DetectionStore(db_path)
    try:
        return {
            "counts": store.counts(),
            "alerts": store.list_alerts(limit=50),
            "events": store.list_events(limit=50),
        }
    finally:
        store.close()


def detection_ingest_fim(fim_db: str, detection_db: str, rules_dir: str) -> dict[str, Any]:
    from detection.engine import DetectionEngine
    from detection.ingest import ingest_fim_db
    from detection.store import DetectionStore

    store = DetectionStore(detection_db)
    try:
        engine = DetectionEngine(rules_dir, store)
        events = ingest_fim_db(fim_db)
        alerts = engine.process_events(events)
        return {"events": len(events), "alerts_raised": len(alerts), "counts": store.counts()}
    finally:
        store.close()


def detection_ingest_telemetry(tel_db: str, detection_db: str, rules_dir: str) -> dict[str, Any]:
    from detection.engine import DetectionEngine
    from detection.ingest import ingest_telemetry_db
    from detection.store import DetectionStore

    store = DetectionStore(detection_db)
    try:
        engine = DetectionEngine(rules_dir, store)
        events = ingest_telemetry_db(tel_db)
        alerts = engine.process_events(events)
        return {"events": len(events), "alerts_raised": len(alerts), "counts": store.counts()}
    finally:
        store.close()


def host_summary() -> dict[str, Any]:
    import platform
    import socket

    from detection.ingest import local_ipv4_addresses

    ensure_backend_imports()
    return {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "local_ips": local_ipv4_addresses(),
    }


def db_paths_from_settings(settings: dict | None = None) -> dict[str, str]:
    settings = settings or load_settings()
    data = Path(settings["data_dir"])
    data.mkdir(parents=True, exist_ok=True)
    return {
        "fim_db": str(data / "fim.db"),
        "telemetry_db": str(data / "telemetry.db"),
        "detection_db": str(data / "detection.db"),
        "reports_dir": settings["reports_dir"],
        "rules_dir": settings["rules_dir"],
        "fim_watch_dir": settings.get("fim_watch_dir", ""),
    }
