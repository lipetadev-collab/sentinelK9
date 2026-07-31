"""
cli.py
------
Unified command-line interface for the Network Asset Scanner.

Subcommands keep learning modules usable while offering one "scan" workflow.
"""

from __future__ import annotations

import argparse
import json
import sys

from .export_reports import export_all, export_json
from .logging_setup import setup_logging
from .pipeline import run_scan
from .port_scan import parse_ports


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Debug logging to console",
    )
    common.add_argument(
        "--log-file",
        default=None,
        help="Also write logs to this file",
    )

    parser = argparse.ArgumentParser(
        prog="sentinelk9-scan",
        description=(
            "SentinelK9 Network Asset Scanner - educational defensive inventory tool. "
            "Only scan systems you own or have permission to test."
        ),
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ---- scan (full pipeline) ----
    scan = sub.add_parser(
        "scan",
        parents=[common],
        help="Full inventory: ping, ports, banners, services, exports",
    )
    scan.add_argument("target", help="CIDR or IP (example: 192.168.56.0/30 or 127.0.0.1)")
    scan.add_argument(
        "--ports",
        default=None,
        help="Comma-separated ports (default: built-in common list)",
    )
    scan.add_argument("--skip-ping", action="store_true", help="Port-scan all hosts even if ping fails")
    scan.add_argument("--no-banners", action="store_true", help="Skip banner grabbing")
    scan.add_argument("--workers", type=int, default=1, help="Threads for port probes per host (default 1)")
    scan.add_argument("--ping-timeout-ms", type=int, default=1000)
    scan.add_argument("--port-timeout", type=float, default=1.0)
    scan.add_argument("--banner-timeout", type=float, default=2.0)
    scan.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Directory for JSON/CSV/HTML reports",
    )
    scan.add_argument(
        "--basename",
        default="scan_report",
        help="Report filename prefix (default: scan_report)",
    )
    scan.add_argument(
        "--json",
        default=None,
        help="Write only JSON to this path",
    )
    scan.add_argument("--quiet", action="store_true", help="Less progress printing")

    # ---- module shortcuts (still useful for learning) ----
    ping = sub.add_parser("ping", parents=[common], help="Ping sweep only")
    ping.add_argument("target", help="CIDR or IP")
    ping.add_argument("--timeout-ms", type=int, default=1000)

    ports = sub.add_parser("ports", parents=[common], help="TCP port scan one host")
    ports.add_argument("ip")
    ports.add_argument("--ports", default=None)
    ports.add_argument("--timeout", type=float, default=1.0)

    banners = sub.add_parser(
        "banners",
        parents=[common],
        help="Banner grab selected ports on one host",
    )
    banners.add_argument("ip")
    banners.add_argument("ports", help='Comma-separated ports')
    banners.add_argument("--timeout", type=float, default=2.0)

    return parser


def _print_scan_summary(inventory: dict) -> None:
    summary = inventory["summary"]
    print()
    print("=" * 60)
    print("Scan summary")
    print("=" * 60)
    print(f"Target:              {inventory['target']}")
    print(f"Candidates:          {summary['candidates']}")
    print(f"Alive hosts:         {summary['alive_hosts']}")
    print(f"Hosts with ports:    {summary['hosts_with_open_ports']}")
    print(f"Open ports total:    {summary['open_ports_total']}")
    print()
    for host in inventory["hosts"]:
        if not host.get("alive"):
            continue
        services = host.get("services") or []
        if not services:
            print(f"  {host['ip']}: alive, no open ports in set")
            continue
        print(f"  {host['ip']}:")
        for svc in services:
            product = f" ({svc['product_hint']})" if svc.get("product_hint") else ""
            print(f"    - {svc['port']}/{svc['service']}{product} [{svc['confidence']}]")


def cmd_scan(args: argparse.Namespace) -> int:
    ports = parse_ports(args.ports) if args.ports else None
    inventory = run_scan(
        target=args.target,
        ports=ports,
        ping_timeout_ms=args.ping_timeout_ms,
        port_timeout_s=args.port_timeout,
        banner_timeout_s=args.banner_timeout,
        skip_ping=args.skip_ping,
        grab_banners=not args.no_banners,
        workers=max(1, args.workers),
        progress=not args.quiet,
    )

    if not args.quiet:
        _print_scan_summary(inventory)

    if args.output_dir:
        paths = export_all(inventory, args.output_dir, basename=args.basename)
        print("Reports written:")
        for kind, path in paths.items():
            print(f"  {kind}: {path}")

    if args.json:
        path = export_json(inventory, args.json)
        print(f"JSON written: {path}")

    if not args.output_dir and not args.json and args.quiet:
        # Still emit JSON to stdout when fully quiet with no files — useful for scripting
        print(json.dumps(inventory, indent=2))

    return 0


def cmd_ping(args: argparse.Namespace) -> int:
    from .ping_sweep import ping_sweep, print_sweep_report, cli_host_start, cli_host_done

    cidr = args.target if "/" in args.target else f"{args.target}/32"
    summary = ping_sweep(
        cidr,
        timeout_ms=args.timeout_ms,
        on_host_start=cli_host_start,
        on_host_done=cli_host_done,
    )
    print_sweep_report(summary)
    return 0


def cmd_ports(args: argparse.Namespace) -> int:
    from .port_scan import scan_host, print_host_report, cli_port_start, cli_port_done

    ports = parse_ports(args.ports) if args.ports else None
    summary = scan_host(
        args.ip,
        ports=ports,
        timeout_s=args.timeout,
        on_port_start=cli_port_start,
        on_port_done=cli_port_done,
    )
    print_host_report(summary)
    return 0


def cmd_banners(args: argparse.Namespace) -> int:
    from .banner_grab import grab_banners, print_banner_report, cli_port_start, cli_port_done

    ports = parse_ports(args.ports)
    summary = grab_banners(
        args.ip,
        ports,
        timeout_s=args.timeout,
        on_port_start=cli_port_start,
        on_port_done=cli_port_done,
    )
    print_banner_report(summary)
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    setup_logging(verbose=args.verbose, log_file=args.log_file)

    print("SentinelK9 - educational defensive scanner")
    print("Only scan systems you own or have permission to test.")
    print()

    handlers = {
        "scan": cmd_scan,
        "ping": cmd_ping,
        "ports": cmd_ports,
        "banners": cmd_banners,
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
