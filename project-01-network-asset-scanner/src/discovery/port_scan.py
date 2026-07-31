"""
port_scan.py
------------
TCP connect scanning: discover which ports on a host accept connections.

Legitimate defensive use:
    Inventory listening services on systems you own or are authorized to assess.
    Do NOT scan third-party networks without permission.
"""

from __future__ import annotations

import argparse
import logging
import socket
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass

logger = logging.getLogger(__name__)

# Small learning-focused port set (NOT a full 1-65535 sweep).
DEFAULT_PORTS: tuple[int, ...] = (
    21,  # FTP
    22,  # SSH
    23,  # Telnet
    25,  # SMTP
    53,  # DNS (TCP)
    80,  # HTTP
    110,  # POP3
    139,  # NetBIOS
    443,  # HTTPS
    445,  # SMB
    3306,  # MySQL
    3389,  # RDP
    8080,  # HTTP alternate
)

PortStartCallback = Callable[[int, int, str, int], None]  # idx, total, ip, port
PortDoneCallback = Callable[[int, int, "PortResult"], None]


@dataclass
class PortResult:
    """Outcome of probing one TCP port on one host."""

    ip: str
    port: int
    open: bool
    detail: str = ""


def scan_port(ip: str, port: int, timeout_s: float = 1.0) -> PortResult:
    """
    Probe a single TCP port using a full connect (TCP connect scan).

    Purpose:
        Answer: "Will this host accept a TCP connection on this port?"

    Inputs:
        ip: IPv4 string, e.g. "192.168.56.10"
        port: integer 1-65535
        timeout_s: seconds to wait before giving up

    Outputs:
        PortResult(open=True/False, detail=...)

    Logic:
        1. Create a TCP socket.
        2. Set a timeout (critical - filtered ports would hang forever).
        3. Try to connect to (ip, port).
        4. Success -> open. Failure/timeout -> not open (v0.1).

    Why connect_ex?
        connect_ex returns an error code instead of raising on failure,
        which keeps the happy-path code simple.
    """
    if not (1 <= port <= 65535):
        raise ValueError(f"Port out of range: {port} (valid: 1-65535)")

    # AF_INET = IPv4, SOCK_STREAM = TCP
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout_s)

    error_code: int | None = None
    try:
        # 0 means success (connected). Non-zero is an errno-style code.
        error_code = sock.connect_ex((ip, port))
    except OSError as exc:
        # Examples: invalid IP, network unreachable, unexpected OS errors
        logger.debug("OS error probing %s:%d -> %s", ip, port, exc)
        return PortResult(ip=ip, port=port, open=False, detail=f"os_error:{exc}")
    finally:
        # Always close - even if connect failed - to avoid leaking sockets.
        sock.close()

    if error_code == 0:
        logger.debug("Open  %s:%d", ip, port)
        return PortResult(ip=ip, port=port, open=True, detail="connected")

    # Closed or filtered - v0.1 does not distinguish yet.
    logger.debug("Closed/filtered %s:%d (code=%s)", ip, port, error_code)
    return PortResult(
        ip=ip,
        port=port,
        open=False,
        detail=f"connect_ex={error_code}",
    )


def parse_ports(ports_text: str) -> list[int]:
    """
    Parse a CLI port list like "22,80,443" into sorted unique ints.
    """
    ports: set[int] = set()
    for part in ports_text.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            value = int(part)
        except ValueError as exc:
            raise ValueError(f"Invalid port value: {part!r}") from exc
        if not (1 <= value <= 65535):
            raise ValueError(f"Port out of range: {value}")
        ports.add(value)
    if not ports:
        raise ValueError("Port list is empty")
    return sorted(ports)


def cli_port_start(index: int, total: int, ip: str, port: int) -> None:
    """CLI: show that a probe is starting."""
    print(f"[{index}/{total}] {ip}:{port} ...", flush=True)


def cli_port_done(index: int, total: int, result: PortResult) -> None:
    """CLI: show whether the port was open."""
    if result.open:
        print(f"    OPEN  {result.ip}:{result.port}")
    else:
        print(f"    -     {result.ip}:{result.port}")


def scan_host(
    ip: str,
    ports: list[int] | None = None,
    timeout_s: float = 1.0,
    on_port_start: PortStartCallback | None = None,
    on_port_done: PortDoneCallback | None = None,
) -> dict[str, object]:
    """
    Scan many TCP ports on one host (sequential).

    Purpose:
        Build a simple open-port inventory for one lab machine.

    Inputs:
        ip: target IPv4
        ports: list of ports; defaults to DEFAULT_PORTS
        timeout_s: per-port timeout
        on_port_start / on_port_done: optional CLI/UI callbacks

    Outputs:
        Summary dict ready for later JSON export.
    """
    port_list = list(ports) if ports is not None else list(DEFAULT_PORTS)
    results: list[PortResult] = []
    open_ports: list[int] = []

    logger.debug("Scanning %s ports=%s timeout=%s", ip, port_list, timeout_s)

    for index, port in enumerate(port_list, start=1):
        if on_port_start is not None:
            on_port_start(index, len(port_list), ip, port)

        result = scan_port(ip, port, timeout_s=timeout_s)
        results.append(result)
        if result.open:
            open_ports.append(port)

        if on_port_done is not None:
            on_port_done(index, len(port_list), result)

    return {
        "ip": ip,
        "method": "tcp_connect",
        "timeout_s": timeout_s,
        "scanned_ports": port_list,
        "open_ports": open_ports,
        "open_count": len(open_ports),
        "results": [asdict(r) for r in results],
    }


def print_host_report(summary: dict[str, object]) -> None:
    """Pretty-print a scan_host() result."""
    scanned = summary["scanned_ports"]
    open_ports = summary["open_ports"]
    assert isinstance(scanned, list)
    assert isinstance(open_ports, list)

    print()
    print("-" * 60)
    print(f"Host:        {summary['ip']}")
    print(f"Method:      {summary['method']}")
    print(f"Ports tried: {len(scanned)}")
    print(f"Open count:  {summary['open_count']}")

    if open_ports:
        print("Open ports:")
        for port in open_ports:
            print(f"  {port}")
    else:
        print("No open ports found in the scanned set.")
        print(
            "Tip: the host may be down, firewalled, or simply not "
            "listening on these common ports."
        )


def build_parser() -> argparse.ArgumentParser:
    """
    argparse gives us a real CLI (help text, flags) instead of hand-rolled argv.
    """
    parser = argparse.ArgumentParser(
        description=(
            "SentinelK9 TCP connect port scanner. "
            "Only scan hosts you own or have permission to test."
        )
    )
    parser.add_argument(
        "ip",
        help="Target IPv4 address (example: 127.0.0.1)",
    )
    parser.add_argument(
        "--ports",
        default=None,
        help='Comma-separated ports (default: built-in common list). Example: "22,80,443"',
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=1.0,
        help="Per-port timeout in seconds (default: 1.0)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """CLI entry: python -m discovery.port_scan 127.0.0.1"""
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        ports = parse_ports(args.ports) if args.ports else None
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print("=" * 60)
    print("SentinelK9 - TCP Port Scanner (connect scan)")
    print("Only scan systems you own or have permission to test.")
    print("=" * 60)
    print(f"Target:  {args.ip}")
    print(f"Timeout: {args.timeout}s")
    print()

    try:
        summary = scan_host(
            args.ip,
            ports=ports,
            timeout_s=args.timeout,
            on_port_start=cli_port_start,
            on_port_done=cli_port_done,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print_host_report(summary)


if __name__ == "__main__":
    main()
