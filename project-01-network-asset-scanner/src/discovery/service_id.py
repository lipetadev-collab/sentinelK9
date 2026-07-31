"""
service_id.py
-------------
Heuristic service identification from port numbers + banners.

Purpose (defensive):
    Label discovered listeners with human-readable service names so
    inventory reports are useful for hardening and monitoring.

This is NOT perfect fingerprinting (Nmap -sV is far richer).
It teaches the same idea: combine well-known ports with banner clues.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

# Well-known TCP ports -> default service name when no better banner clue exists.
WELL_KNOWN_SERVICES: dict[int, str] = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    135: "epmap",
    139: "netbios-ssn",
    143: "imap",
    443: "https",
    445: "microsoft-ds",
    3306: "mysql",
    3389: "ms-wbt-server",  # RDP
    5432: "postgresql",
    5900: "vnc",
    8080: "http-proxy",
}

# Banner regexes: (pattern, service_name, optional product group name)
# Checked in order; first match wins.
BANNER_RULES: list[tuple[re.Pattern[str], str, str | None]] = [
    (re.compile(r"^SSH-(?P<proto>[\d.]+)-(?P<product>\S+)", re.I), "ssh", "product"),
    (re.compile(r"^220[ \-].*FTP", re.I), "ftp", None),
    (re.compile(r"^220[ \-].*(SMTP|ESMTP)", re.I), "smtp", None),
    (re.compile(r"^HTTP/\d\.\d", re.I), "http", None),
    (re.compile(r"Server:\s*(?P<product>[^\s]+)", re.I), "http", "product"),
    (re.compile(r"OpenSSH", re.I), "ssh", None),
    (re.compile(r"nginx", re.I), "http", None),
    (re.compile(r"Apache", re.I), "http", None),
    (re.compile(r"Microsoft-IIS", re.I), "http", None),
    (re.compile(r"MySQL", re.I), "mysql", None),
]


@dataclass
class ServiceGuess:
    """Best-effort service label for one open port."""

    port: int
    service: str
    product_hint: str
    confidence: str  # "high" | "medium" | "low"
    source: str  # "banner" | "port" | "banner+port" | "unknown"
    banner: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def identify_service(port: int, banner: str = "") -> ServiceGuess:
    """
    Guess the service for an open port.

    Logic:
        1. Try banner rules (strongest signal when present).
        2. Fall back to well-known port map.
        3. Otherwise mark unknown.
    """
    cleaned = (banner or "").strip()
    port_default = WELL_KNOWN_SERVICES.get(port)

    if cleaned:
        for pattern, service_name, product_group in BANNER_RULES:
            match = pattern.search(cleaned)
            if not match:
                continue

            product = ""
            if product_group and product_group in match.groupdict():
                product = match.group(product_group) or ""
            elif service_name == "http" and "Server:" in cleaned:
                # Extra pass for Server header if rule didn't capture it
                server_match = re.search(r"Server:\s*([^\s]+)", cleaned, re.I)
                if server_match:
                    product = server_match.group(1)

            # If banner says HTTP but port map says https, prefer https label on 443
            if service_name == "http" and port == 443:
                service_name = "https"

            confidence = "high"
            source = "banner"
            if port_default and port_default.split("-")[0] in {
                service_name,
                "http",
                "https",
                "microsoft",
            }:
                source = "banner+port"
            elif port_default and port_default != service_name:
                # Banner disagrees with common port usage — still trust banner more
                confidence = "medium"
                source = "banner"

            return ServiceGuess(
                port=port,
                service=service_name,
                product_hint=product,
                confidence=confidence,
                source=source,
                banner=cleaned,
            )

    if port_default:
        return ServiceGuess(
            port=port,
            service=port_default,
            product_hint="",
            confidence="medium" if not cleaned else "low",
            source="port",
            banner=cleaned,
        )

    return ServiceGuess(
        port=port,
        service="unknown",
        product_hint="",
        confidence="low",
        source="unknown",
        banner=cleaned,
    )


def identify_open_ports(
    open_ports: list[int],
    banners_by_port: dict[int, str] | None = None,
) -> list[ServiceGuess]:
    """Identify each open port, optionally using grabbed banners."""
    banners_by_port = banners_by_port or {}
    return [
        identify_service(port, banners_by_port.get(port, ""))
        for port in open_ports
    ]
