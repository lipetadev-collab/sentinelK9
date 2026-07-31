"""
Path helpers for the SentinelK9 desktop GUI.

Why: desktop apps need stable locations for DBs/reports whether run from
source or from a frozen PyInstaller executable.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def repo_root() -> Path:
    """SentinelK9 repository root (parent of sentinel_lab/)."""
    # PyInstaller one-folder/one-file support (read-only unpack dir vs writable root)
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def ensure_backend_imports() -> None:
    """Add existing project src/ folders to sys.path (no backend rewrite)."""
    root = repo_root()
    candidates = [
        root / "project-01-network-asset-scanner" / "src",
        root / "project-02-file-integrity-monitor" / "src",
        root / "project-03-system-telemetry" / "src",
        root / "project-04-detection-engineering-lab" / "src",
    ]
    for path in candidates:
        text = str(path)
        if path.is_dir() and text not in sys.path:
            sys.path.insert(0, text)


def default_config() -> dict:
    root = repo_root()
    return {
        "data_dir": str(root / "data"),
        "reports_dir": str(root / "reports"),
        "rules_dir": str(root / "project-04-detection-engineering-lab" / "rules"),
        "fim_watch_dir": str(root / "project-02-file-integrity-monitor" / "lab_watch"),
        "confirm_scans": True,
        "theme": "dark_cyber",
        "telemetry_interval_ms": 5000,
    }


def config_path() -> Path:
    return Path(default_config()["data_dir"]) / "sentinelk9_settings.json"


def load_settings() -> dict:
    cfg = default_config()
    path = config_path()
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    Path(cfg["data_dir"]).mkdir(parents=True, exist_ok=True)
    Path(cfg["reports_dir"]).mkdir(parents=True, exist_ok=True)
    return cfg


def save_settings(settings: dict) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return path
