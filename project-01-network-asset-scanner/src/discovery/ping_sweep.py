"""
ping_sweep.py
-------------
Host discovery Step 2: ask each IP "are you there?" using the OS ping tool.

Legitimate defensive use:
    Inventory devices on networks you own or are authorized to assess.
    Do NOT scan third-party networks without permission.
"""

from __future__ import annotations

import logging
import platform
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass

from .network_range import hosts_from_network, parse_network

logger = logging.getLogger(__name__)

# Optional callbacks keep I/O out of the core sweep logic.
HostStartCallback = Callable[[int, int, str], None]  # index, total, ip
HostDoneCallback = Callable[[int, int, "PingResult"], None]


@dataclass
class PingResult:
    """One probe outcome for a single IP address."""

    ip: str
    alive: bool
    # Optional detail for debugging (return code / error text)
    detail: str = ""


def build_ping_command(ip: str, timeout_ms: int = 1000) -> list[str]:
    """
    Build a platform-correct ping command.

    Purpose:
        Windows and Linux/macOS use different ping flags.
        We hide that difference behind one function.

    Inputs:
        ip: Target IPv4 string, e.g. "192.168.56.1"
        timeout_ms: How long to wait for a reply (milliseconds)

    Outputs:
        Argument list suitable for subprocess.run([...])

    Why a list (not one string)?
        Passing a list avoids shell injection issues. Never do:
        subprocess.run(f"ping {ip}", shell=True) with untrusted input.
    """
    system = platform.system().lower()

    if system == "windows":
        # -n 1  -> send 1 echo request
        # -w N  -> timeout in milliseconds
        return ["ping", "-n", "1", "-w", str(timeout_ms), ip]

    # Linux / macOS (and most Unix-like systems)
    # -c 1 -> send 1 echo request
    # Timeout flags differ slightly by OS:
    #   Linux often uses -W seconds
    #   macOS uses -W milliseconds in some versions
    # We use seconds (rounded up) for broader Linux compatibility,
    # and still wrap the whole call with subprocess timeout as a backstop.
    timeout_s = max(1, (timeout_ms + 999) // 1000)
    return ["ping", "-c", "1", "-W", str(timeout_s), ip]


def ping_host(ip: str, timeout_ms: int = 1000) -> PingResult:
    """
    Ping a single host once.

    Purpose:
        Decide whether one IP appears reachable via ICMP echo.

    Inputs:
        ip: IPv4 string
        timeout_ms: Per-probe wait budget

    Outputs:
        PingResult(alive=True/False, detail=...)

    Logic:
        1. Build the OS ping command.
        2. Run it without using the shell.
        3. Return code 0 usually means "got a reply".
        4. Anything else -> treat as not alive (for v0.1).
    """
    cmd = build_ping_command(ip, timeout_ms=timeout_ms)
    # subprocess timeout = OS wait + small buffer so we don't hang forever
    proc_timeout_s = max(2.0, (timeout_ms / 1000.0) + 1.0)

    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,  # don't spam the console with ping text
            text=True,
            timeout=proc_timeout_s,
            check=False,  # we interpret return codes ourselves
        )
    except subprocess.TimeoutExpired:
        logger.debug("Ping timed out for %s", ip)
        return PingResult(ip=ip, alive=False, detail="subprocess_timeout")
    except FileNotFoundError:
        # ping binary missing from PATH - serious environment problem
        return PingResult(ip=ip, alive=False, detail="ping_not_found")
    except OSError as exc:
        return PingResult(ip=ip, alive=False, detail=f"os_error:{exc}")

    alive = completed.returncode == 0
    detail = f"returncode={completed.returncode}"
    logger.debug("Ping %s -> alive=%s (%s)", ip, alive, detail)
    return PingResult(ip=ip, alive=alive, detail=detail)


def cli_host_start(index: int, total: int, ip: str) -> None:
    """Print a 'starting probe' line for the CLI."""
    print(f"[{index}/{total}] Probing {ip} ...", flush=True)


def cli_host_done(index: int, total: int, result: PingResult) -> None:
    """Print an UP/down line after each probe for the CLI."""
    label = "UP  " if result.alive else "down"
    print(f"    {label} {result.ip}")


def ping_sweep(
    cidr: str,
    timeout_ms: int = 1000,
    on_host_start: HostStartCallback | None = None,
    on_host_done: HostDoneCallback | None = None,
) -> dict[str, object]:
    """
    Ping every usable host in a CIDR range (sequential).

    Purpose:
        Build a simple "who is up?" inventory for a lab subnet.

    Inputs:
        cidr: e.g. "192.168.56.0/24"
        timeout_ms: per-host ping timeout
        on_host_start / on_host_done: optional CLI/UI callbacks.
            Tests leave both as None so output stays clean.

    Outputs:
        A result dictionary ready for later JSON export.

    Note:
        Sequential = one host after another. Slow but easy to understand
        and debug. Concurrency comes in a later lesson.
    """
    # Parse once; derive hosts from the same object (no double parse).
    network = parse_network(cidr)
    hosts = hosts_from_network(network)

    results: list[PingResult] = []
    alive_hosts: list[str] = []

    logger.debug("Starting ping sweep of %s (%d hosts)", network, len(hosts))

    for index, ip in enumerate(hosts, start=1):
        if on_host_start is not None:
            on_host_start(index, len(hosts), ip)

        result = ping_host(ip, timeout_ms=timeout_ms)
        results.append(result)
        if result.alive:
            alive_hosts.append(ip)

        if on_host_done is not None:
            on_host_done(index, len(hosts), result)

    return {
        "target": str(network),
        "method": "icmp_ping",
        "timeout_ms": timeout_ms,
        "scanned": len(hosts),
        "alive_count": len(alive_hosts),
        "alive": alive_hosts,
        # Full detail kept for debugging / future reports
        "results": [asdict(r) for r in results],
    }


def print_sweep_report(summary: dict[str, object]) -> None:
    """Pretty-print a ping_sweep() result dict to the console."""
    print()
    print("-" * 60)
    print(f"Scanned: {summary['scanned']}")
    print(f"Alive:   {summary['alive_count']}")

    alive = summary["alive"]
    assert isinstance(alive, list)

    if alive:
        print("Alive hosts:")
        for ip in alive:
            print(f"  {ip}")
    else:
        print("No hosts responded to ping.")
        print(
            "Tip: a host can be UP but block ICMP - "
            "we will add TCP-based discovery later."
        )


def configure_logging(verbose: bool = False) -> None:
    """Set up basic logging. Verbose mode is useful while learning."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> None:
    """
    CLI entry for ping sweep.

    Examples (from src/):
        python -m discovery 192.168.56.0/30
        python -m discovery 192.168.56.0/24 --verbose
    """
    args = sys.argv[1:]
    verbose = "--verbose" in args or "-v" in args
    args = [a for a in args if a not in {"--verbose", "-v"}]

    configure_logging(verbose=verbose)

    cidr = args[0] if args else "192.168.56.0/24"

    print("=" * 60)
    print("SentinelK9 - Host Discovery (ICMP ping sweep)")
    print("Only scan networks you own or have permission to test.")
    print("=" * 60)
    print(f"Target: {cidr}")
    print()

    try:
        # Core logic has no print(); CLI supplies progress callbacks.
        summary = ping_sweep(
            cidr,
            on_host_start=cli_host_start,
            on_host_done=cli_host_done,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print_sweep_report(summary)


if __name__ == "__main__":
    main()
