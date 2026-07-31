"""
SentinelK9 desktop GUI entry point.

Run from the SentinelK9 repository root:

    python -m sentinel_lab.main
"""

from __future__ import annotations

import sys
from pathlib import Path


def _bootstrap_path() -> None:
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))


def main() -> int:
    _bootstrap_path()

    from PySide6.QtWidgets import QApplication

    from sentinel_lab.services.paths import ensure_backend_imports, load_settings
    from sentinel_lab.ui.main_window import MainWindow

    ensure_backend_imports()
    load_settings()  # ensure data dirs exist

    app = QApplication(sys.argv)
    app.setApplicationName("SentinelK9")
    app.setOrganizationName("SentinelK9")

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
