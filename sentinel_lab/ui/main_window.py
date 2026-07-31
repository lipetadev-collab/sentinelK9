"""Main application window — Matrix command-center chrome."""

from __future__ import annotations

import socket

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.ui.pages.dashboard import DashboardPage
from sentinel_lab.ui.pages.detection_page import DetectionPage
from sentinel_lab.ui.pages.fim import FimPage
from sentinel_lab.ui.pages.scanner import ScannerPage
from sentinel_lab.ui.pages.settings_page import SettingsPage
from sentinel_lab.ui.pages.telemetry_page import TelemetryPage
from sentinel_lab.ui.styles import APP_QSS


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SentinelK9 // COMMAND CENTER")
        self.resize(1440, 900)
        self.app_state: dict = {}

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(168)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)

        brand = QLabel("SENTINELK9")
        brand.setObjectName("Brand")
        side_layout.addWidget(brand)
        tag = QLabel("DEFENSIVE OPS")
        tag.setObjectName("Muted")
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(tag)

        self.stack = QStackedWidget()
        self.pages = {
            "dashboard": DashboardPage(self.app_state),
            "scanner": ScannerPage(self.app_state),
            "fim": FimPage(self.app_state),
            "telemetry": TelemetryPage(self.app_state),
            "detection": DetectionPage(self.app_state),
            "settings": SettingsPage(self.app_state),
        }
        order = ["dashboard", "scanner", "fim", "telemetry", "detection", "settings"]
        labels = {
            "dashboard": "> DASHBOARD",
            "scanner": "> SCANNER",
            "fim": "> FIM",
            "telemetry": "> TELEMETRY",
            "detection": "> DETECTION",
            "settings": "> SETTINGS",
        }
        self.nav_buttons: dict[str, QPushButton] = {}
        for key in order:
            btn = QPushButton(labels[key])
            btn.setObjectName("NavButton")
            btn.setProperty("active", "false")
            btn.clicked.connect(lambda checked=False, k=key: self.navigate(k))
            side_layout.addWidget(btn)
            self.nav_buttons[key] = btn
            self.stack.addWidget(self.pages[key])

        side_layout.addStretch()
        foot = QLabel("v1.0 | LAB MODE\nNO SIM TRAFFIC")
        foot.setObjectName("Muted")
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        side_layout.addWidget(foot)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(6, 6, 6, 6)
        content_layout.setSpacing(4)

        header = QHBoxLayout()
        self.page_title = QLabel("// DASHBOARD")
        self.page_title.setObjectName("PageTitle")
        self.host_label = QLabel(f"NODE {socket.gethostname()}")
        self.host_label.setObjectName("Muted")
        header.addWidget(self.page_title)
        header.addStretch()
        header.addWidget(self.host_label)
        content_layout.addLayout(header)
        content_layout.addWidget(self.stack, 1)

        layout.addWidget(sidebar)
        layout.addWidget(content, 1)

        status = QStatusBar()
        self.setStatusBar(status)
        status.showMessage("STATUS: READY | CHANNEL: LOCAL-HOST ONLY")

        for page in self.pages.values():
            if hasattr(page, "status_message"):
                page.status_message.connect(self._set_status)
            if hasattr(page, "status_message") and hasattr(self.pages["dashboard"], "terminal"):
                page.status_message.connect(self.pages["dashboard"].terminal.log)

        self.setStyleSheet(APP_QSS)
        self.navigate("dashboard")

    def navigate(self, key: str) -> None:
        titles = {
            "dashboard": "// DASHBOARD",
            "scanner": "// NETWORK SCANNER",
            "fim": "// FILE INTEGRITY MONITOR",
            "telemetry": "// SYSTEM TELEMETRY",
            "detection": "// DETECTION LAB",
            "settings": "// SETTINGS",
        }
        index = list(self.pages.keys()).index(key)
        self.stack.setCurrentIndex(index)
        self.page_title.setText(titles[key])
        for name, btn in self.nav_buttons.items():
            btn.setProperty("active", "true" if name == key else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        page = self.pages[key]
        if hasattr(page, "refresh"):
            page.refresh()
        if hasattr(page, "reload"):
            page.reload()
        if hasattr(page, "reload_events") and key == "fim":
            page.reload_events()

    def _set_status(self, message: str) -> None:
        self.statusBar().showMessage(f"STATUS: {message}")

    def closeEvent(self, event) -> None:  # noqa: N802
        session = self.app_state.get("fim_session")
        if session is not None and session.running:
            session.stop()
        dash = self.pages.get("dashboard")
        if dash is not None and hasattr(dash, "shutdown"):
            dash.shutdown()
        tel = self.pages.get("telemetry")
        if tel is not None and hasattr(tel, "_timer"):
            tel._timer.stop()
        fim = self.pages.get("fim")
        if fim is not None and hasattr(fim, "_timer"):
            fim._timer.stop()
        super().closeEvent(event)
