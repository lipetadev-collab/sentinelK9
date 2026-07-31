"""
cli.py
------
CLI for collecting telemetry, exporting JSON, and running the dashboard.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .collectors import collect_snapshot
from .dashboard import run_dashboard
from .logging_setup import setup_logging
from .storage import TelemetryStore


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-v", "--verbose", action="store_true")
    common.add_argument("--log-file", default=None)

    parser = argparse.ArgumentParser(
        prog="sentinelk9-telemetry",
        description=(
            "SentinelK9 System Telemetry Collector - educational host metrics. "
            "Collects data from the local machine only."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    once = sub.add_parser("once", parents=[common], help="Collect one snapshot and print/save JSON")
    once.add_argument("-o", "--output", default=None, help="Write JSON to this path")
    once.add_argument("--db", default=None, help="Also store snapshot in SQLite DB")
    once.add_argument("--process-limit", type=int, default=25)

    sample = sub.add_parser("sample", parents=[common], help="Collect N snapshots on an interval")
    sample.add_argument("--db", default="telemetry.db", help="SQLite path")
    sample.add_argument("--count", type=int, default=5)
    sample.add_argument("--interval", type=float, default=2.0)
    sample.add_argument("--process-limit", type=int, default=25)

    dash = sub.add_parser("dashboard", parents=[common], help="Run local Flask dashboard")
    dash.add_argument("--host", default="127.0.0.1")
    dash.add_argument("--port", type=int, default=8080)
    dash.add_argument("--db", default="telemetry.db")

    hist = sub.add_parser("history", parents=[common], help="Show recent stored snapshots summary")
    hist.add_argument("--db", default="telemetry.db")
    hist.add_argument("--limit", type=int, default=10)

    return parser


def cmd_once(args: argparse.Namespace) -> int:
    snap = collect_snapshot(process_limit=args.process_limit)
    text = json.dumps(snap, indent=2)

    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {path}")
    else:
        print(text)

    if args.db:
        store = TelemetryStore(args.db)
        try:
            row_id = store.save_snapshot(snap)
            print(f"Stored snapshot id={row_id} in {Path(args.db).resolve()}")
        finally:
            store.close()
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    store = TelemetryStore(args.db)
    try:
        for i in range(1, args.count + 1):
            snap = collect_snapshot(process_limit=args.process_limit)
            row_id = store.save_snapshot(snap)
            cpu = snap["cpu"]["percent_total"]
            mem = snap["memory"]["virtual"]["percent"]
            print(f"[{i}/{args.count}] id={row_id} cpu={cpu}% mem={mem}%")
            if i < args.count:
                time.sleep(args.interval)
        store.prune(keep=500)
    finally:
        store.close()
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    run_dashboard(host=args.host, port=args.port, db_path=args.db)
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    store = TelemetryStore(args.db)
    try:
        rows = store.history(limit=args.limit)
    finally:
        store.close()

    if not rows:
        print("No snapshots stored yet. Run: python -m telemetry sample --db ...")
        return 0

    print(f"{'ID':>6}  {'Collected At':<28}  {'CPU%':>6}  {'MEM%':>6}")
    for row in rows:
        print(
            f"{row['id']:>6}  {str(row['collected_at']):<28}  "
            f"{float(row['cpu_percent'] or 0):6.1f}  {float(row['mem_percent'] or 0):6.1f}"
        )
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=args.verbose, log_file=args.log_file)

    print("SentinelK9 Telemetry - local host metrics only")
    print()

    handlers = {
        "once": cmd_once,
        "sample": cmd_sample,
        "dashboard": cmd_dashboard,
        "history": cmd_history,
    }
    try:
        code = handlers[args.command](args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    sys.exit(code)


if __name__ == "__main__":
    main()
