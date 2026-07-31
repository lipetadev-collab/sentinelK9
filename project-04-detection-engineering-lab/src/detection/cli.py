"""
cli.py
------
CLI for the Detection Engineering Lab (real local data only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dashboard import run_dashboard
from .engine import DetectionEngine
from .ingest import collect_local_events, ingest_fim_db, ingest_telemetry_db, local_ipv4_addresses
from .logging_setup import setup_logging
from .rules import load_rules
from .store import DetectionStore


def _default_rules_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "rules"


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-v", "--verbose", action="store_true")
    common.add_argument("--log-file", default=None)
    common.add_argument("--json-logs", action="store_true", help="Structured JSON log lines")
    common.add_argument("--db", default="detection.db")
    common.add_argument(
        "--rules",
        default=str(_default_rules_dir()),
        help="Directory of JSON detection rules",
    )

    parser = argparse.ArgumentParser(
        prog="sentinelk9-detection",
        description=(
            "SentinelK9 Detection Engineering Lab - educational SOC detections. "
            "Uses real local-host telemetry and optional FIM/telemetry databases you own."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("rules", parents=[common], help="List loaded detection rules")

    collect = sub.add_parser(
        "collect-local",
        parents=[common],
        help="Collect live metrics/processes from this machine and evaluate rules",
    )
    collect.add_argument("--process-limit", type=int, default=40)
    collect.add_argument("-o", "--output", default=None, help="Write alerts JSON")

    fim = sub.add_parser("ingest-fim", parents=[common], help="Ingest Project 2 FIM SQLite DB")
    fim.add_argument("fim_db", help="Path to fim.db")

    tel = sub.add_parser(
        "ingest-telemetry",
        parents=[common],
        help="Ingest Project 3 telemetry SQLite DB",
    )
    tel.add_argument("telemetry_db", help="Path to telemetry.db")

    report = sub.add_parser("report", parents=[common], help="Print alert/event summary")
    report.add_argument("--json", default=None, help="Write full JSON report")

    dash = sub.add_parser("dashboard", parents=[common], help="SOC-style local dashboard")
    dash.add_argument("--host", default="127.0.0.1", help="Bind address (default localhost)")
    dash.add_argument("--port", type=int, default=8090)

    return parser


def cmd_rules(args: argparse.Namespace) -> int:
    rules = load_rules(args.rules)
    print(f"Loaded {len(rules)} rules from {args.rules}")
    for rule in rules:
        corr = f" correlator={rule.correlation_key}" if rule.correlation_key else ""
        print(
            f"  {rule.rule_id:12} [{rule.severity:8}] {rule.title} "
            f"| MITRE {rule.mitre_technique}{corr}"
        )
    return 0


def cmd_collect_local(args: argparse.Namespace) -> int:
    ips = local_ipv4_addresses()
    print(f"Collecting live data from local host IPs: {', '.join(ips) if ips else '127.0.0.1 only'}")

    store = DetectionStore(args.db)
    engine = DetectionEngine(args.rules, store)
    events = collect_local_events(process_limit=args.process_limit)
    alerts = engine.process_events(events)

    print()
    print(f"Processed events: {len(events)}")
    print(f"Alerts raised:    {len(alerts)}")
    print(f"Store counts:     {store.counts()}")
    if not alerts:
        print(
            "Note: no rule thresholds matched this sample "
            "(common on a quiet host). Events were still stored."
        )

    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps([a.to_dict() for a in alerts], indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {path}")
    store.close()
    return 0


def cmd_ingest_fim(args: argparse.Namespace) -> int:
    store = DetectionStore(args.db)
    engine = DetectionEngine(args.rules, store)
    events = ingest_fim_db(args.fim_db)
    alerts = engine.process_events(events)
    print(f"Ingested FIM events: {len(events)} | alerts: {len(alerts)}")
    store.close()
    return 0


def cmd_ingest_telemetry(args: argparse.Namespace) -> int:
    store = DetectionStore(args.db)
    engine = DetectionEngine(args.rules, store)
    events = ingest_telemetry_db(args.telemetry_db)
    alerts = engine.process_events(events)
    print(f"Ingested telemetry events: {len(events)} | alerts: {len(alerts)}")
    store.close()
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    store = DetectionStore(args.db)
    counts = store.counts()
    alerts = store.list_alerts(limit=50)
    events = store.list_events(limit=50)
    store.close()

    print("=" * 60)
    print("Detection Lab Report")
    print("=" * 60)
    print(f"Events: {counts['events']} | Alerts: {counts['alerts']} | Open: {counts['open_alerts']}")
    print()
    print("Alerts:")
    if not alerts:
        print("  (none)")
    for alert in alerts[:20]:
        print(
            f"  [{alert.get('severity')}] {alert.get('rule_id')} "
            f"{alert.get('title')} ({alert.get('mitre_technique')})"
        )

    if args.json:
        path = Path(args.json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"counts": counts, "alerts": alerts, "events": events}, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {path}")
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    run_dashboard(args.db, host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=args.verbose, log_file=args.log_file, json_logs=args.json_logs)

    print("SentinelK9 Detection Lab - real local-host data only")
    print()

    handlers = {
        "rules": cmd_rules,
        "collect-local": cmd_collect_local,
        "ingest-fim": cmd_ingest_fim,
        "ingest-telemetry": cmd_ingest_telemetry,
        "report": cmd_report,
        "dashboard": cmd_dashboard,
    }
    try:
        code = handlers[args.command](args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    sys.exit(code)


if __name__ == "__main__":
    main()
