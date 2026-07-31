# Architecture — Network Asset Scanner

## Goal

Produce a **lab asset inventory**: which hosts are up, which TCP ports are open, what banners/services look like, and export that inventory for review.

## High-level flow

```text
                 ┌──────────────┐
                 │  CLI (cli.py)│
                 └──────┬───────┘
                        │
                        ▼
               ┌─────────────────┐
               │  pipeline.run_scan │
               └─────────┬─────────┘
                         │
       ┌─────────────────┼─────────────────┐
       ▼                 ▼                 ▼
 network_range      ping_sweep        port_scan
 (CIDR → IPs)      (alive?)         (open ports)
                                           │
                                           ▼
                                     banner_grab
                                           │
                                           ▼
                                      service_id
                                           │
                                           ▼
                                    export_reports
                                 (JSON / CSV / HTML)
```

## Components

| Module | Responsibility |
|--------|----------------|
| `network_range` | Parse CIDR; list usable host IPs (`ipaddress`) |
| `ping_sweep` | ICMP reachability via OS `ping` |
| `port_scan` | TCP connect scan (`socket.connect_ex`) |
| `banner_grab` | Read-first + optional HTTP `HEAD` probe |
| `service_id` | Heuristic labels from port + banner regexes |
| `pipeline` | Orchestrates the full scan; optional threads for ports |
| `export_reports` | Persist inventory artifacts |
| `logging_setup` | Console + optional file audit trail |
| `cli` | Subcommands: `scan`, `ping`, `ports`, `banners` |

## Inventory schema (simplified)

```json
{
  "target": "192.168.56.0/30",
  "started_at": "...",
  "finished_at": "...",
  "summary": { "alive_hosts": 1, "open_ports_total": 2 },
  "hosts": [
    {
      "ip": "192.168.56.10",
      "alive": true,
      "open_ports": [22, 80],
      "services": [
        {
          "port": 22,
          "service": "ssh",
          "product_hint": "OpenSSH_9.6",
          "confidence": "high",
          "banner": "SSH-2.0-OpenSSH_9.6"
        }
      ]
    }
  ]
}
```

## Design choices

| Choice | Why |
|--------|-----|
| Stdlib only | Fewer deps; focus on fundamentals |
| TCP connect scan | No admin/raw sockets required |
| Sequential ping, optional threaded ports | Easy to debug first; speed when needed |
| Heuristic service ID | Teach the idea without shipping Nmap’s DB |
| Callbacks for progress | Keep core functions library-friendly |

## Trust boundaries

- Input: operator-supplied CIDR/IP and ports
- Output: local report files + console
- Network: only destinations the operator chooses

Always treat scan results as **hints**, not ground truth (firewalls, fake banners, filtered ports).
