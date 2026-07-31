"""
banner_grab.py
--------------
Basic banner grabbing: read early service text from an open TCP port.

Legitimate defensive use:
    Identify services/versions on systems you own or are authorized to assess.
    This is inventory/fingerprinting - not exploitation.
"""

from __future__ import annotations

import argparse
import logging
import socket
import sys
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass

logger = logging.getLogger(__name__)

# Cap how much we read so a chatty service cannot flood memory/output.
MAX_BANNER_BYTES = 1024

# Python 3.10+ prefers TimeoutError; some paths still raise socket.timeout.
_SOCKET_TIMEOUTS = (TimeoutError, socket.timeout)

PortStartCallback = Callable[[int, int, str, int], None]
PortDoneCallback = Callable[[int, int, "BannerResult"], None]


@dataclass
class BannerResult:
    """Outcome of a banner grab against one ip:port."""

    ip: str
    port: int
    ok: bool
    banner: str
    method: str  # "read_first", "http_probe", "none", "error"
    detail: str = ""


def _fail(
    ip: str,
    port: int,
    method: str,
    detail: str,
) -> BannerResult:
    """Build a consistent unsuccessful BannerResult."""
    return BannerResult(
        ip=ip,
        port=port,
        ok=False,
        banner="",
        method=method,
        detail=detail,
    )


def _decode_banner(data: bytes) -> str:
    """
    Convert raw bytes to a printable string safely.

    Network data is bytes. Services may send non-UTF8 content.
    'replace' avoids crashes on weird bytes.
    """
    text = data.decode("utf-8", errors="replace")
    # Collapse whitespace for readable one-line CLI output
    return " ".join(text.strip().split())


def _http_probe_bytes(ip: str) -> bytes:
    """
    Minimal HTTP probe.

    HEAD asks for headers only (lighter than GET).
    HTTP/1.0 keeps the request simple for learning.
    """
    request = (
        f"HEAD / HTTP/1.0\r\n"
        f"Host: {ip}\r\n"
        f"User-Agent: SentinelK9-lab-banner-grab\r\n"
        f"Connection: close\r\n"
        f"\r\n"
    )
    return request.encode("ascii")


def build_probe(ip: str, port: int) -> bytes | None:
    """
    Return an optional active probe for ports that often stay silent.

    Returns:
        bytes to send, or None for read-first-only ports.
    """
    if port in {80, 8080}:
        return _http_probe_bytes(ip)
    # 443 needs TLS before HTTP - out of scope for v0.1
    return None


def grab_banner(ip: str, port: int, timeout_s: float = 2.0) -> BannerResult:
    """
    Connect to ip:port and try to obtain a service banner.

    Purpose:
        Turn "port open" into "what did the service say?"

    Strategy:
        1. TCP connect with timeout.
        2. Try read-first (many services speak first: SSH/SMTP/FTP).
        3. If empty and a known probe exists (HTTP), send probe and read again.
        4. Normalize and return.

    Inputs:
        ip, port, timeout_s

    Outputs:
        BannerResult
    """
    if not (1 <= port <= 65535):
        raise ValueError(f"Port out of range: {port}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout_s)

    try:
        # Use connect() (not connect_ex) so settimeout() is honored.
        # On Windows, connect_ex + timeout can return 10035 (WSAEWOULDBLOCK)
        # meaning "in progress" without waiting - a common beginner trap.
        try:
            sock.connect((ip, port))
        except _SOCKET_TIMEOUTS:
            return _fail(ip, port, "error", "connect_timeout")
        except OSError as exc:
            return _fail(ip, port, "error", f"connect_error:{exc}")

        # --- Step A: read-first ---
        data = b""
        try:
            data = sock.recv(MAX_BANNER_BYTES)
        except _SOCKET_TIMEOUTS:
            logger.debug("Read-first timeout on %s:%d", ip, port)
            data = b""
        except OSError as exc:
            return _fail(ip, port, "error", f"recv_error:{exc}")

        if data:
            return BannerResult(
                ip=ip,
                port=port,
                ok=True,
                banner=_decode_banner(data),
                method="read_first",
                detail=f"bytes={len(data)}",
            )

        # --- Step B: optional active probe ---
        probe = build_probe(ip, port)
        if probe is None:
            return _fail(ip, port, "none", "no_banner_no_probe")

        try:
            sock.sendall(probe)
            data = sock.recv(MAX_BANNER_BYTES)
        except _SOCKET_TIMEOUTS:
            return _fail(ip, port, "http_probe", "probe_timeout")
        except OSError as exc:
            return _fail(ip, port, "error", f"probe_error:{exc}")

        if data:
            return BannerResult(
                ip=ip,
                port=port,
                ok=True,
                banner=_decode_banner(data),
                method="http_probe",
                detail=f"bytes={len(data)}",
            )

        return _fail(ip, port, "http_probe", "empty_after_probe")
    finally:
        sock.close()


def grab_banners(
    ip: str,
    ports: Iterable[int],
    timeout_s: float = 2.0,
    on_port_start: PortStartCallback | None = None,
    on_port_done: PortDoneCallback | None = None,
) -> dict[str, object]:
    """
    Grab banners for many ports on one host.

    Purpose:
        Usually fed by open ports from scan_host().
    """
    port_list = list(ports)
    results: list[BannerResult] = []
    found: list[dict[str, object]] = []

    for index, port in enumerate(port_list, start=1):
        if on_port_start is not None:
            on_port_start(index, len(port_list), ip, port)

        result = grab_banner(ip, port, timeout_s=timeout_s)
        results.append(result)

        if result.ok and result.banner:
            found.append(
                {
                    "port": result.port,
                    "banner": result.banner,
                    "method": result.method,
                }
            )

        if on_port_done is not None:
            on_port_done(index, len(port_list), result)

    return {
        "ip": ip,
        "timeout_s": timeout_s,
        "scanned_ports": port_list,
        "banner_count": len(found),
        "banners": found,
        "results": [asdict(r) for r in results],
    }


def cli_port_start(index: int, total: int, ip: str, port: int) -> None:
    print(f"[{index}/{total}] Grabbing {ip}:{port} ...", flush=True)


def cli_port_done(index: int, total: int, result: BannerResult) -> None:
    if result.ok and result.banner:
        # Truncate ultra-long banners for readable console output
        preview = result.banner if len(result.banner) <= 120 else result.banner[:117] + "..."
        print(f"    OK ({result.method}): {preview}")
    else:
        print(f"    -  ({result.method}): {result.detail or 'no banner'}")


def print_banner_report(summary: dict[str, object]) -> None:
    banners = summary["banners"]
    scanned = summary["scanned_ports"]
    assert isinstance(banners, list)
    assert isinstance(scanned, list)

    print()
    print("-" * 60)
    print(f"Host:          {summary['ip']}")
    print(f"Ports tried:   {len(scanned)}")
    print(f"Banners found: {summary['banner_count']}")

    if banners:
        print("Banners:")
        for item in banners:
            assert isinstance(item, dict)
            print(f"  {item['port']}: {item['banner']}")
    else:
        print("No banners recovered.")
        print(
            "Tip: many ports (and HTTPS/443 without TLS) will not yield "
            "a simple plaintext banner."
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "SentinelK9 basic banner grabber. "
            "Only use on systems you own or have permission to test."
        )
    )
    parser.add_argument("ip", help="Target IPv4 address")
    parser.add_argument(
        "ports",
        help='Comma-separated ports, e.g. "22,80,443"',
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="Socket timeout in seconds (default: 2.0)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """CLI: python -m discovery.banner_grab 127.0.0.1 135,445"""
    # Local import to avoid circular imports if port_scan later imports us.
    from .port_scan import parse_ports

    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        ports = parse_ports(args.ports)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print("=" * 60)
    print("SentinelK9 - Basic Banner Grabber")
    print("Only probe systems you own or have permission to test.")
    print("Note: HTTPS/443 TLS fingerprinting is out of scope for v0.1.")
    print("=" * 60)
    print(f"Target:  {args.ip}")
    print(f"Ports:   {ports}")
    print(f"Timeout: {args.timeout}s")
    print()

    summary = grab_banners(
        args.ip,
        ports,
        timeout_s=args.timeout,
        on_port_start=cli_port_start,
        on_port_done=cli_port_done,
    )
    print_banner_report(summary)


if __name__ == "__main__":
    main()
