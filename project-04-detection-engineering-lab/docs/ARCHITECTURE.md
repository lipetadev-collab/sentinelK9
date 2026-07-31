# Architecture — Detection Engineering Lab

## Goal

Teach how defenders turn raw observations into **detections**: normalize -> rule match / correlate -> alert -> triage UI.

## Pipeline

```text
  Live local host (psutil) / FIM DB / Telemetry DB
                 │
                 ▼
            Event (schema)
                 │
        ┌────────┴────────┐
        ▼                 ▼
  Atomic rules      Correlation windows
        │                 │
        └────────┬────────┘
                 ▼
              Alerts
                 │
        ┌────────┴────────┐
        ▼                 ▼
     SQLite store     SOC dashboard
```

No attack simulator is included. All runtime inputs are live host metrics or databases produced by your own lab tools.

## Rule types

| Type | Example | Idea |
|------|---------|------|
| Atomic / IOC-like | process name contains `mimikatz` | Single-event match |
| Threshold | CPU >= 90% | Metric exceedance |
| Behavioural correlation | >=5 `fim_modified` in 60s | TTP-style burst |

Rules live in `/rules/*.json` and include `mitre_technique` for ATT&CK learning.
