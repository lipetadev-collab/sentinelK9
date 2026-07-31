# SentinelK9 — System Telemetry Collector (Project 3)

Educational **host observability** toolkit for your lab machine.

Collect CPU, memory, disk, OS info, processes, and network stats; store snapshots in SQLite; view a local Flask dashboard.

> Collects telemetry from **this computer only**. Do not expose the dashboard to untrusted networks.

## Features

1. CPU metrics  
2. Memory metrics  
3. Disk metrics  
4. Operating system information  
5. Process inventory  
6. Network interface information  
7. Network usage statistics  
8. Local dashboard (Flask)  
9. SQLite snapshot history  
10. CLI (`once`, `sample`, `history`, `dashboard`)

## Install

```powershell
cd project-03-system-telemetry
pip install -r requirements.txt
```

## Quick start

```powershell
cd src

# One JSON snapshot
python -m telemetry once -o ..\reports\snapshot.json --db ..\data\telemetry.db

# Sample a few times
python -m telemetry sample --db ..\data\telemetry.db --count 3 --interval 1

# View history
python -m telemetry history --db ..\data\telemetry.db

# Local dashboard (open browser)
python -m telemetry dashboard --host 127.0.0.1 --port 8080 --db ..\data\telemetry.db
```

Then open http://127.0.0.1:8080

## Tests

```powershell
cd project-03-system-telemetry
python -m unittest discover -s tests -v
```

## Docs

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/SETUP.md](docs/SETUP.md)
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
- [docs/LEARNING_NOTES.md](docs/LEARNING_NOTES.md)
- [docs/ROADMAP.md](docs/ROADMAP.md)

## Security scope

**In scope:** local metrics, learning observability concepts.  
**Out of scope:** remote agent fleets, stealth monitoring of third-party systems, exposing dashboards publicly without auth.
