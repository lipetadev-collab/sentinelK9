"""
cli.py
------
Command-line interface for the File Integrity Monitor.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .baseline import build_baseline, verify_baseline
from .database import FIMDatabase
from .logging_setup import setup_logging
from .monitor import start_monitor
from .reports import build_report, export_html_report, export_json_report, print_text_report


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-v", "--verbose", action="store_true")
    common.add_argument("--log-file", default=None)
    common.add_argument(
        "--db",
        default="fim.db",
        help="SQLite database path (default: fim.db)",
    )

    parser = argparse.ArgumentParser(
        prog="sentinelk9-fim",
        description=(
            "SentinelK9 File Integrity Monitor - educational defensive FIM. "
            "Monitor only directories you own or are authorized to watch."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", parents=[common], help="Create DB and build baseline")
    init_p.add_argument("path", help="Directory to protect / baseline")
    init_p.add_argument(
        "--keep-old",
        action="store_true",
        help="Do not clear previous baseline before rebuilding",
    )

    watch = sub.add_parser("watch", parents=[common], help="Real-time monitor a directory")
    watch.add_argument("path", help="Directory to monitor")
    watch.add_argument(
        "--init",
        action="store_true",
        help="Build/replace baseline before watching",
    )

    verify = sub.add_parser("verify", parents=[common], help="One-shot compare live files vs baseline")
    verify.add_argument("path", help="Directory to verify")

    report = sub.add_parser("report", parents=[common], help="Print/export FIM report")
    report.add_argument("--root", default="", help="Optional watch-root label for the report")
    report.add_argument("--json", default=None, help="Write JSON report to path")
    report.add_argument("--html", default=None, help="Write HTML report to path")

    return parser


def cmd_init(args: argparse.Namespace) -> int:
    db = FIMDatabase(args.db)
    try:
        result = build_baseline(args.path, db, replace=not args.keep_old)
    finally:
        db.close()

    print(f"Baseline built for: {result['root']}")
    print(f"Files hashed:       {result['files_hashed']}")
    if result["errors"]:
        print(f"Errors:             {len(result['errors'])}")
        for err in result["errors"]:
            print(f"  - {err}")
    print(f"Database:           {Path(args.db).resolve()}")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    db = FIMDatabase(args.db)
    root = Path(args.path).resolve()

    if args.init or not db.list_baseline():
        print("Building baseline before watch...")
        build_baseline(root, db, replace=True)

    observer = start_monitor(root, db)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    finally:
        observer.stop()
        observer.join(timeout=5)
        db.close()
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    db = FIMDatabase(args.db)
    try:
        result = verify_baseline(args.path, db)
    finally:
        db.close()

    print(f"Verify root: {result['root']}")
    print(f"OK:          {result['ok']}")
    print(f"Created:     {result['created']}")
    print(f"Modified:    {result['modified']}")
    print(f"Deleted:     {result['deleted']}")
    return 0 if result["ok"] else 2


def cmd_report(args: argparse.Namespace) -> int:
    db = FIMDatabase(args.db)
    try:
        report = build_report(db, root=args.root)
    finally:
        db.close()

    print_text_report(report)
    if args.json:
        path = export_json_report(report, args.json)
        print(f"JSON report: {path}")
    if args.html:
        path = export_html_report(report, args.html)
        print(f"HTML report: {path}")
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=args.verbose, log_file=args.log_file)

    print("SentinelK9 FIM - educational defensive monitoring")
    print("Monitor only paths you own or are authorized to watch.")
    print()

    handlers = {
        "init": cmd_init,
        "watch": cmd_watch,
        "verify": cmd_verify,
        "report": cmd_report,
    }
    try:
        code = handlers[args.command](args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    sys.exit(code)


if __name__ == "__main__":
    main()
