# SentinelK9 Desktop GUI

PySide6 command-center UI over the SentinelK9 backends. The GUI calls existing discovery, FIM, telemetry, and detection modules through thin adapters — backends are not rewritten.

## Run (development)

```powershell
cd SentinelK9
pip install -r sentinel_lab\requirements-gui.txt
python -m sentinel_lab.main
```

Or double-click `run_sentinelk9.bat`.

## Architecture

```text
sentinel_lab/              # Python package folder (import name)
  main.py                  # entry point
  ui/                      # windows & pages
  services/backend.py      # thin adapters → discovery / fim / telemetry / detection
```

Product name: **SentinelK9**. The folder `sentinel_lab` is only the Python module path.

## Packaging

See [docs/PACKAGING.md](docs/PACKAGING.md) for PyInstaller Windows/Linux builds (`SentinelK9.exe`).
