"""
pipeline.py
-----------
End-to-end lab scanner: discover hosts -> port scan -> banners -> service IDs.

Purpose:
    One coherent inventory workflow instead of running modules by hand.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from .banner_grab import grab_banner
from .network_range import hosts_from_network, parse_network
from .ping_sweep import ping_host
from .port_scan import DEFAULT_PORTS, scan_port
from .service_id import identify_service

logger = logging.getLogger("discovery.pipeline")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _scan_ports_on_host(
    ip: str,
    ports: list[int],
    timeout_s: float,
    workers: int,
) -> list[int]:
    """Return open ports for one host (optional thread pool)."""
    open_ports: list[int] = []

    if workers <= 1:
        for port in ports:
            result = scan_port(ip, port, timeout_s=timeout_s)
            if result.open:
                open_ports.append(port)
        return open_ports

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(scan_port, ip, port, timeout_s): port for port in ports
        }
        for future in as_completed(futures):
            result = future.result()
            if result.open:
                open_ports.append(result.port)

    return sorted(open_ports)


def run_scan(
    target: str,
    ports: list[int] | None = None,
    ping_timeout_ms: int = 1000,
    port_timeout_s: float = 1.0,
    banner_timeout_s: float = 2.0,
    skip_ping: bool = False,
    grab_banners: bool = True,
    workers: int = 1,
    progress: bool = True,
) -> dict[str, Any]:
    """
    Run a full asset scan against a CIDR or single host.

    Inputs:
        target: CIDR (192.168.56.0/24) or single IP (treated as /32)
        ports: TCP ports to check (default common list)
        skip_ping: if True, port-scan every host in range (slower, finds ICMP-silent hosts)
        grab_banners: attempt banners on open ports
        workers: thread count for per-host port probes

    Output:
        Inventory dictionary suitable for JSON/CSV/HTML export.
    """
    port_list = list(ports) if ports is not None else list(DEFAULT_PORTS)

    # Allow bare IP as a one-host "network"
    cidr = target if "/" in target else f"{target}/32"
    network = parse_network(cidr)
    candidates = hosts_from_network(network)

    inventory: dict[str, Any] = {
        "tool": "SentinelK9 Network Asset Scanner",
        "method": "icmp_ping+tcp_connect+banner+heuristic_service_id",
        "target": str(network),
        "started_at": _utc_now(),
        "finished_at": "",
        "options": {
            "ports": port_list,
            "ping_timeout_ms": ping_timeout_ms,
            "port_timeout_s": port_timeout_s,
            "banner_timeout_s": banner_timeout_s,
            "skip_ping": skip_ping,
            "grab_banners": grab_banners,
            "workers": workers,
        },
        "summary": {
            "candidates": len(candidates),
            "alive_hosts": 0,
            "hosts_with_open_ports": 0,
            "open_ports_total": 0,
        },
        "hosts": [],
    }

    logger.info(
        "Scan start target=%s hosts=%d ports=%d",
        network,
        len(candidates),
        len(port_list),
    )

    for index, ip in enumerate(candidates, start=1):
        if progress:
            print(f"[{index}/{len(candidates)}] Host {ip}", flush=True)

        alive = True
        if not skip_ping:
            ping_result = ping_host(ip, timeout_ms=ping_timeout_ms)
            alive = ping_result.alive
            if progress:
                print(f"    ping: {'UP' if alive else 'down'}")
            if not alive:
                inventory["hosts"].append(
                    {
                        "ip": ip,
                        "alive": False,
                        "open_ports": [],
                        "services": [],
                    }
                )
                continue

        inventory["summary"]["alive_hosts"] += 1
        open_ports = _scan_ports_on_host(ip, port_list, port_timeout_s, workers)
        if progress:
            print(f"    open ports: {open_ports if open_ports else 'none'}")

        services: list[dict[str, Any]] = []
        for port in open_ports:
            banner_text = ""
            banner_method = ""
            if grab_banners:
                banner = grab_banner(ip, port, timeout_s=banner_timeout_s)
                if banner.ok:
                    banner_text = banner.banner
                    banner_method = banner.method
                elif progress:
                    print(f"    banner {port}: ({banner.method}) {banner.detail}")

            guess = identify_service(port, banner_text)
            service_dict = guess.to_dict()
            service_dict["banner_method"] = banner_method
            services.append(service_dict)
            if progress and banner_text:
                print(f"    {port}/{guess.service}: {banner_text[:80]}")
            elif progress:
                print(f"    {port}/{guess.service} (no banner)")

        if open_ports:
            inventory["summary"]["hosts_with_open_ports"] += 1
            inventory["summary"]["open_ports_total"] += len(open_ports)

        inventory["hosts"].append(
            {
                "ip": ip,
                "alive": True,
                "open_ports": open_ports,
                "services": services,
            }
        )

    inventory["finished_at"] = _utc_now()
    logger.info(
        "Scan finished alive=%d with_ports=%d open_total=%d",
        inventory["summary"]["alive_hosts"],
        inventory["summary"]["hosts_with_open_ports"],
        inventory["summary"]["open_ports_total"],
    )
    return inventory
