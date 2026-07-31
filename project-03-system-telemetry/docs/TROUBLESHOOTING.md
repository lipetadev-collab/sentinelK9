# Troubleshooting

## `No module named telemetry`

```powershell
cd project-03-system-telemetry\src
python -m telemetry -h
```

## `No module named psutil` / `flask`

```powershell
pip install -r requirements.txt
```

## Dashboard won't open

- Confirm the process is running
- Try http://127.0.0.1:8080
- Check if another app owns port 8080 (`--port 8081`)

## CPU always shows 0%

First samples can be low/zero depending on timing. Use `sample` with an interval, or refresh the dashboard (it recollects every 5s).

## Access denied on some processes

Normal on Windows without elevation. The collector skips processes it cannot read.
