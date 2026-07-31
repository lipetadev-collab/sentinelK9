# Troubleshooting

## No alerts after `collect-local`

Events are still stored. Alerts only appear when real conditions match rules (CPU/mem/disk ≥ 90%, suspicious process names, FIM bursts, etc.). Check:

```powershell
python -m detection report --db ..\data\detection.db
```

## Rules directory not found

```powershell
python -m detection rules --rules ..\rules
```

## Correlation alert not firing

Needs enough **real** matching FIM events inside the window (default 5 modifies / 60s). Run Project 2 against a folder, change many files, then `ingest-fim`.

## Flask / psutil import error

```powershell
pip install -r requirements.txt
```
