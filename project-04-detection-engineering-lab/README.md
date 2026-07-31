# SentinelK9 — Detection Engineering Lab (Project 4)

Educational **detection engineering** lab: normalize **real** local-host events, evaluate rules, correlate behaviour, raise MITRE-mapped alerts, and review them on a local SOC-style dashboard.

> Uses live data from **this machine** (and optional FIM/telemetry DBs you generated). No attack simulation.

## Features

1. Rule engine (JSON rules)
2. Event processing / normalization
3. Event correlation (time-window bursts)
4. Alerting system (console + SQLite)
5. Local SOC dashboard (Flask)
6. Structured JSON logging option
7. **Live local collection** (`collect-local`) via psutil
8. Ingest from Project 2 FIM DB (real monitors)
9. Ingest from Project 3 telemetry DB (real snapshots)
10. MITRE ATT&CK technique labels on rules

## Install

```powershell
cd project-04-detection-engineering-lab
pip install -r requirements.txt
```

## Quick start (real local data)

```powershell
cd src

python -m detection rules

# Collect live CPU/mem/disk/process data from this host
python -m detection collect-local --db ..\data\detection.db -o ..\reports\alerts.json

python -m detection report --db ..\data\detection.db
python -m detection dashboard --db ..\data\detection.db --port 8090
```

Open http://127.0.0.1:8090

### Optional: prior projects (also real data)

```powershell
python -m detection ingest-fim ..\..\project-02-file-integrity-monitor\data\fim.db --db ..\data\detection.db
python -m detection ingest-telemetry ..\..\project-03-system-telemetry\data\telemetry.db --db ..\data\detection.db
```

## Note on alerts

On a quiet machine you may get **events without alerts**. That is expected — rules only fire when real thresholds/patterns match (e.g. CPU ≥ 90%).

## Tests

```powershell
python -m unittest discover -s tests -v
```
