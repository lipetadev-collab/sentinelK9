# Learning Notes — Project 1

## Networking

- **CIDR** describes a block of addresses (`192.168.56.0/24`)
- **ICMP ping** tests rough reachability; it can be blocked
- **TCP ports** are service endpoints; connect scans check listeners
- **Open / closed / filtered** behave differently (accept / refuse / drop)
- **Banners** are early service text; not all services send them
- **Service ID** combines well-known ports + banner patterns (heuristics)

## Python

- `ipaddress` for safe subnet math
- `subprocess` list-args (never untrusted `shell=True`)
- `socket` for TCP connect / send / recv
- `concurrent.futures.ThreadPoolExecutor` for simple parallelism
- `argparse` subcommands for a real CLI
- `unittest` + `unittest.mock` for network-free tests
- `logging` for audit-friendly output
- `json` / `csv` / HTML string templates for reporting

## Security engineering mindset

- Scope first (what am I allowed to touch?)
- Inventory before defense
- Results are hints — validate important findings
- Keep tools modular: parse → probe → enrich → report
- Separate library logic from CLI printing

## Interview talking points you can defend

1. Explain TCP three-way handshake and connect scanning
2. Why ping-only discovery is incomplete
3. Difference between port open and service identified
4. How you would baseline lab assets over time using JSON/CSV exports
5. Why unauthorized scanning is unacceptable
