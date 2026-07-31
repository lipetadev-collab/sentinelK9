# Architecture — System Telemetry Collector

## Goal

Produce local host telemetry for learning **observability**: what is running, how busy the machine is, and how that changes over time.

## Flow

```text
  CLI / Dashboard
        │
        ▼
  collectors.py  ──►  snapshot JSON
        │
        ▼
  storage.py (SQLite)
        │
        ▼
  dashboard Flask UI + /api/snapshot
```

## Modules

| Module | Role |
|--------|------|
| `collectors` | psutil/platform metric gathering |
| `storage` | SQLite snapshot history |
| `dashboard` | Flask UI + JSON APIs |
| `cli` | once/sample/history/dashboard |
| `logging_setup` | console/file logs |

## Why these metrics?

| Signal | Defensive / ops use |
|--------|---------------------|
| CPU/mem spikes | Possible malware, runaway jobs, capacity issues |
| Disk full | Log floods, ransomware, failed backups |
| Process list | Unexpected software inventory |
| Network IO | Unusual data movement clues (not full PCAP) |

This is **telemetry**, not detection — Project 4 builds detection on top of events/metrics.
