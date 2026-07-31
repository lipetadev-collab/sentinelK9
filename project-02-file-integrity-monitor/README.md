# SentinelK9 — File Integrity Monitor (Project 2)

Educational **defensive** File Integrity Monitoring (FIM) for a lab directory.

Track file creates, modifications, and deletes using **SHA-256** hashes, store evidence in **SQLite**, raise **alerts**, and export **reports**.

> Monitor only directories you own or are authorized to watch.

## Features

1. Real-time monitoring (watchdog)
2. File creation detection
3. File deletion detection
4. File modification detection (content hash change)
5. SHA-256 hashing
6. Alert generation (console + DB)
7. SQLite storage (baseline, events, alerts)
8. Reporting (text / JSON / HTML)
9. One-shot `verify` mode (no daemon required)
10. CLI (`init`, `watch`, `verify`, `report`)

## Requirements

- Python 3.10+
- `watchdog` (see `requirements.txt`)

```powershell
cd project-02-file-integrity-monitor
pip install -r requirements.txt
```

## Quick start

```powershell
cd project-02-file-integrity-monitor\src

# 1) Create a lab folder and baseline it
mkdir ..\lab_watch
echo hello > ..\lab_watch\notes.txt
python -m fim init ..\lab_watch --db ..\data\fim.db

# 2) Real-time monitor (Ctrl+C to stop)
python -m fim watch ..\lab_watch --db ..\data\fim.db

# In another terminal, change a file and watch alerts appear:
#   echo changed > ..\lab_watch\notes.txt
#   echo new > ..\lab_watch\new.txt
#   del ..\lab_watch\new.txt

# 3) One-shot verification
python -m fim verify ..\lab_watch --db ..\data\fim.db

# 4) Report
python -m fim report --db ..\data\fim.db --root ..\lab_watch --json ..\reports\fim.json --html ..\reports\fim.html
```

## Tests

```powershell
cd project-02-file-integrity-monitor
python -m unittest discover -s tests -v
```

## Docs

| Doc | Purpose |
|-----|---------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Component design |
| [docs/SETUP.md](docs/SETUP.md) | Install & run |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common issues |
| [docs/LEARNING_NOTES.md](docs/LEARNING_NOTES.md) | Concepts practiced |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Status / next project |

## Security scope

**In scope:** lab integrity monitoring, change detection, evidence storage.

**Out of scope:** hiding from defenders, offensive tampering tools, monitoring systems without authorization.
