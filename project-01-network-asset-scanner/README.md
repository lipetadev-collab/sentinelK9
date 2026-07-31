# SentinelK9 — Network Asset Scanner (Project 1)

Educational, **defensive** network inventory tool for your personal lab.

Discover live hosts, find open TCP ports, grab basic banners, guess services, and export JSON/CSV/HTML reports.

> **Legal / ethical use only.** Scan only systems you own or have explicit permission to test. This project is for learning cybersecurity and Python — not unauthorized access.

## Features

1. Host discovery (CIDR → host list)
2. ICMP ping sweep
3. TCP connect port scanning
4. Basic banner grabbing (read-first + simple HTTP probe)
5. Heuristic service identification
6. JSON export
7. CSV export
8. HTML reporting
9. Logging (console + optional file)
10. Unified CLI (`scan`, `ping`, `ports`, `banners`)

## Requirements

- Python **3.10+** (3.11/3.12/3.14 fine)
- Standard library only (no third-party packages required)
- OS `ping` available on PATH (Windows/Linux/macOS)

## Quick start

```powershell
cd project-01-network-asset-scanner\src

# Help
python -m discovery -h

# Safe local smoke test (your machine only)
python -m discovery scan 127.0.0.1 --ports 135,445,80,443 --skip-ping -o ..\reports --log-file ..\logs\scan.log

# Tiny lab subnet example
python -m discovery scan 192.168.56.0/30 --workers 8 -o ..\reports
```

Reports appear under `reports\` as `scan_report.json`, `.csv`, and `.html`.

## Learning modules (run separately)

```powershell
python -m discovery ping 192.168.56.0/30
python -m discovery ports 127.0.0.1 --ports 22,80,135,445
python -m discovery banners 127.0.0.1 135,445
python -m discovery.network_range 192.168.56.0/30
```

## Tests

```powershell
cd project-01-network-asset-scanner
python -m unittest discover -s tests -v
```

## Project layout

```text
project-01-network-asset-scanner/
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SETUP.md
│   ├── TROUBLESHOOTING.md
│   ├── LEARNING_NOTES.md
│   └── ROADMAP.md
├── src/discovery/
│   ├── network_range.py
│   ├── ping_sweep.py
│   ├── port_scan.py
│   ├── banner_grab.py
│   ├── service_id.py
│   ├── export_reports.py
│   ├── logging_setup.py
│   ├── pipeline.py
│   └── cli.py
└── tests/
```

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How components fit together |
| [docs/SETUP.md](docs/SETUP.md) | Environment setup |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common failures |
| [docs/LEARNING_NOTES.md](docs/LEARNING_NOTES.md) | Concepts you practiced |
| [docs/ROADMAP.md](docs/ROADMAP.md) | What is done / what is next |

## Security scope

**In scope:** lab inventory, exposure awareness, learning TCP/IP and Python.

**Out of scope:** malware, exploits, credential theft, persistence, scanning third-party networks.

## License / portfolio note

Built as Project 1 of the SentinelK9 learning roadmap (asset scanner → FIM → telemetry → detection engineering).
