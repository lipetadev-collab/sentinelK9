# Architecture — File Integrity Monitor

## Goal

Detect unauthorized or unexpected file changes in a lab directory by comparing live content hashes to a trusted baseline.

## Flow

```text
                 ┌────────────┐
                 │  CLI (fim) │
                 └─────┬──────┘
           ┌───────────┼───────────┐
           ▼           ▼           ▼
        baseline     monitor     reports
           │           │           │
           └─────► SQLite DB ◄─────┘
                     │
                     ▼
                   alerts
```

### Modes

1. **init** — walk directory, SHA-256 each file, store baseline  
2. **watch** — watchdog events → hash → compare → event/alert/update baseline  
3. **verify** — one-shot re-hash vs baseline (cron-friendly)  
4. **report** — export recent events/alerts  

## Modules

| Module | Role |
|--------|------|
| `hasher` | SHA-256 files in chunks |
| `database` | SQLite baseline/events/alerts |
| `baseline` | Build + verify snapshot |
| `monitor` | watchdog event handler |
| `alerts` | severity + console/DB alerts |
| `reports` | JSON/HTML/text |
| `cli` | operator interface |

## Why SHA-256?

If file bytes change, the digest changes with overwhelming probability. Defenders use this to spot ransomware encryption, webshell drops, and config tampering.

## Why SQLite?

Local, zero-admin storage for lab evidence and history — similar in spirit to how agents persist findings before shipping to a SIEM.
