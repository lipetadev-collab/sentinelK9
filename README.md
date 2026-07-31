# SentinelK9

Defensive cybersecurity learning lab: four backend modules plus a desktop command-center GUI. Built for authorized lab use only — scan and monitor systems you own or have explicit permission to test.

## What’s included

| Module | Purpose |
|--------|---------|
| `project-01-network-asset-scanner` | Host discovery, TCP port scan, banners, service ID, JSON/CSV/HTML export |
| `project-02-file-integrity-monitor` | SHA-256 baselines, live watch, SQLite events/alerts, verify + reports |
| `project-03-system-telemetry` | CPU/memory/disk/process/network metrics, SQLite history, Flask dashboard |
| `project-04-detection-engineering-lab` | Rule engine, correlation, alerts, local-host collection, SOC web UI |
| `sentinel_lab` | **SentinelK9** PySide6 desktop app over the backends |

Detection uses **real local-host data only** (no attack traffic simulator).

## Requirements

- Python 3.10+
- Windows, Linux, or macOS
- GUI extras: see `sentinel_lab/requirements-gui.txt`
- Per-project deps: each `project-0N-*/requirements.txt` (project 01 is stdlib-only)

## Quick start — desktop GUI

```powershell
cd SentinelK9
pip install -r sentinel_lab\requirements-gui.txt
python -m sentinel_lab.main
```

Or run `sentinel_lab\run_sentinelk9.bat`.

Windows packaging notes: `sentinel_lab/docs/PACKAGING.md`.

### GUI pages

- **Dashboard** — live process inventory, gauges, FIM summary, detection alerts
- **Scanner** — network asset discovery against allowed targets
- **FIM** — baseline, monitor, verify, export
- **Telemetry** — live host metrics and optional DB snapshots
- **Detection** — collect local signals, ingest FIM/telemetry DBs, review alerts
- **Settings** — data paths, watch folder, refresh interval

Default runtime data lives under `data/`; exports under `reports/` (both gitignored).

## Backend CLIs (optional)

Run from each project’s `src` directory (or with that path on `PYTHONPATH`).

```powershell
# Network scanner
cd project-01-network-asset-scanner\src
python -m discovery scan 127.0.0.1 --ports 135,445,80,443 --skip-ping -o ..\reports

# File integrity monitor
cd project-02-file-integrity-monitor\src
pip install -r ..\requirements.txt
python -m fim init <watch_dir> --db ..\..\data\fim.db
python -m fim watch <watch_dir> --db ..\..\data\fim.db

# Telemetry
cd project-03-system-telemetry\src
pip install -r ..\requirements.txt
python -m telemetry once
python -m telemetry dashboard

# Detection lab (local collect only)
cd project-04-detection-engineering-lab\src
pip install -r ..\requirements.txt
python -m detection collect-local --db ..\..\data\detection.db --rules ..\rules
```

See each project’s README for full flags, learning notes, and safety notes.

## Layout

```text
SentinelK9/
  project-01-network-asset-scanner/
  project-02-file-integrity-monitor/
  project-03-system-telemetry/
  project-04-detection-engineering-lab/
  sentinel_lab/                 # desktop GUI (import package name)
  data/                         # local DBs (created at runtime)
  reports/                      # exported reports
```

## Safety

- Use only on assets you are authorized to assess.
- Prefer loopback and isolated lab networks for scanning practice.
- Do not expose the Flask dashboards beyond localhost without additional controls.
