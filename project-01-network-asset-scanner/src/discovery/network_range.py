"""
network_range.py
----------------
Turn a CIDR network string into a list of host IP addresses.

This is Step 1 of host discovery: figure out *who to ask*
before we ping anyone.
"""

from __future__ import annotations

import ipaddress
from ipaddress import IPv4Network

# Soft safety limit for console output only.
# Parsing a huge range is still allowed; dumping 65k lines is not helpful.
MAX_HOSTS_TO_PRINT = 512


def parse_network(cidr: str) -> IPv4Network:
    """
    Convert a CIDR string into an IPv4Network object.

    Purpose:
        Validate user input and build a network object Python understands.

    Inputs:
        cidr: A string like "192.168.56.0/24"

    Outputs:
        An IPv4Network instance representing that subnet.

    Raises:
        ValueError: If the string is not a valid IPv4 network.
    """
    # strict=False allows "192.168.56.10/24" (host bits set) and
    # still treats it as the correct network 192.168.56.0/24.
    # Beginners often paste a host IP with a prefix; this is friendlier.
    try:
        network = ipaddress.ip_network(cidr, strict=False)
    except ValueError as exc:
        # Re-raise with a clearer message for learners / CLI users.
        raise ValueError(
            f"Invalid CIDR network: {cidr!r}. "
            f"Expected something like '192.168.56.0/24'."
        ) from exc

    # For v0.1 we only support IPv4. IPv6 is a later learning topic.
    if not isinstance(network, IPv4Network):
        raise ValueError(
            f"Only IPv4 networks are supported right now, got: {cidr!r}"
        )

    return network


def hosts_from_network(network: IPv4Network) -> list[str]:
    """
    Return usable host IPs from an already-parsed network object.

    Purpose:
        Avoid parsing the same CIDR string more than once.
    """
    # network.hosts() yields IPv4Address objects one by one.
    # We convert each to str so the rest of our tool works with simple strings.
    return [str(ip) for ip in network.hosts()]


def list_host_ips(cidr: str) -> list[str]:
    """
    Return all usable host IP addresses inside a CIDR range.

    Purpose:
        Produce the target list for a future ping sweep.

    Inputs:
        cidr: A string like "192.168.56.0/24"

    Outputs:
        A list of IP strings, e.g. ["192.168.56.1", "192.168.56.2", ...]

    Notes:
        - For normal subnets (not /31 or /32), .hosts() skips the network
          and broadcast addresses (e.g. .0 and .255 in a /24).
        - Very small networks (/31, /32) are special cases in real networking;
          ipaddress.hosts() handles them according to Python's rules.
    """
    return hosts_from_network(parse_network(cidr))


def summarize_range(cidr: str) -> dict[str, object]:
    """
    Build a small summary dict for learning and later JSON export.

    Purpose:
        Make the result inspectable without printing raw lists only.

    Inputs:
        cidr: A string like "192.168.56.0/24"

    Outputs:
        A dictionary with network metadata and the host list.
    """
    # Parse once, then derive hosts from that object (no double work).
    network = parse_network(cidr)
    hosts = hosts_from_network(network)

    return {
        "cidr": str(network),
        "network_address": str(network.network_address),
        "broadcast_address": str(network.broadcast_address),
        "prefix_length": network.prefixlen,
        "num_addresses_total": network.num_addresses,
        "num_hosts": len(hosts),
        "hosts": hosts,
    }


def main() -> None:
    """
    Manual test entry point.

    Run from the src/ directory:
        python -m discovery
        python -m discovery 192.168.56.0/30
    """
    import sys

    # Default lab-style range if the user passes nothing.
    # Change this later to match YOUR lab subnet.
    cidr = sys.argv[1] if len(sys.argv) > 1 else "192.168.56.0/24"

    try:
        summary = summarize_range(cidr)
    except ValueError as exc:
        # Friendly CLI failure instead of a raw traceback for bad input.
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"CIDR:              {summary['cidr']}")
    print(f"Network address:   {summary['network_address']}")
    print(f"Broadcast address: {summary['broadcast_address']}")
    print(f"Prefix length:     /{summary['prefix_length']}")
    print(f"Total addresses:   {summary['num_addresses_total']}")
    print(f"Host addresses:    {summary['num_hosts']}")
    print()

    hosts = summary["hosts"]
    assert isinstance(hosts, list)  # help type-checkers / readers

    if len(hosts) > MAX_HOSTS_TO_PRINT:
        print(
            f"Hosts: (showing first {MAX_HOSTS_TO_PRINT} of {len(hosts)})"
        )
        hosts_to_show = hosts[:MAX_HOSTS_TO_PRINT]
    else:
        print("Hosts:")
        hosts_to_show = hosts

    for ip in hosts_to_show:
        print(f"  {ip}")


if __name__ == "__main__":
    main()
