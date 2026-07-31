"""Detection Lab page — real local data only."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.services import backend
from sentinel_lab.services.paths import load_settings
from sentinel_lab.ui.widgets import section_title
from sentinel_lab.ui.workers import run_in_thread


class DetectionPage(QWidget):
    status_message = Signal(str)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state

        root = QVBoxLayout(self)
        root.addWidget(section_title("Detection Lab"))

        self.stats = QLabel("Stats: —")
        self.stats.setObjectName("Muted")
        root.addWidget(self.stats)

        btns = QHBoxLayout()
        self.collect_btn = QPushButton("Collect Local")
        self.collect_btn.setObjectName("Primary")
        self.fim_btn = QPushButton("Ingest FIM DB…")
        self.tel_btn = QPushButton("Ingest Telemetry DB…")
        self.refresh_btn = QPushButton("Refresh")
        self.collect_btn.clicked.connect(self.collect_local)
        self.fim_btn.clicked.connect(self.ingest_fim)
        self.tel_btn.clicked.connect(self.ingest_telemetry)
        self.refresh_btn.clicked.connect(self.reload)
        for b in (self.collect_btn, self.fim_btn, self.tel_btn, self.refresh_btn):
            btns.addWidget(b)
        btns.addStretch()
        root.addLayout(btns)

        root.addWidget(QLabel("Alerts"))
        self.alerts = QTableWidget(0, 5)
        self.alerts.setHorizontalHeaderLabels(["Time", "Sev", "Rule", "Title", "MITRE"])
        self.alerts.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.alerts)

        root.addWidget(QLabel("Event timeline"))
        self.events = QTableWidget(0, 4)
        self.events.setHorizontalHeaderLabels(["Time", "Type", "Source", "Message"])
        self.events.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.events)

        self.reload()

    def _paths(self) -> dict:
        return backend.db_paths_from_settings(load_settings())

    def collect_local(self) -> None:
        self.collect_btn.setEnabled(False)
        paths = self._paths()

        def work():
            return backend.detection_collect_local(
                paths["detection_db"],
                paths["rules_dir"],
                process_limit=25,
            )

        run_in_thread(self, work, self._on_collect_done, self._on_fail)

    def _on_collect_done(self, result: object) -> None:
        self.collect_btn.setEnabled(True)
        assert isinstance(result, dict)
        self.reload()
        self.status_message.emit(
            f"Local collect done — events={result.get('events')} alerts={result.get('alerts_raised')}"
        )

    def ingest_fim(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select FIM DB", "", "SQLite (*.db)")
        if not path:
            return
        paths = self._paths()

        def work():
            return backend.detection_ingest_fim(path, paths["detection_db"], paths["rules_dir"])

        run_in_thread(self, work, lambda r: self._on_ingest_done("FIM", r), self._on_fail)

    def ingest_telemetry(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Telemetry DB", "", "SQLite (*.db)")
        if not path:
            return
        paths = self._paths()

        def work():
            return backend.detection_ingest_telemetry(path, paths["detection_db"], paths["rules_dir"])

        run_in_thread(self, work, lambda r: self._on_ingest_done("Telemetry", r), self._on_fail)

    def _on_ingest_done(self, label: str, result: object) -> None:
        assert isinstance(result, dict)
        self.reload()
        self.status_message.emit(
            f"{label} ingest — events={result.get('events')} alerts={result.get('alerts_raised')}"
        )

    def reload(self) -> None:
        paths = self._paths()
        data = backend.detection_summary(paths["detection_db"])
        c = data["counts"]
        self.stats.setText(
            f"Stats:  Events {c.get('events', 0)}   Alerts {c.get('alerts', 0)}   "
            f"Open {c.get('open_alerts', 0)}"
        )

        self.alerts.setRowCount(0)
        for row in data.get("alerts", []):
            r = self.alerts.rowCount()
            self.alerts.insertRow(r)
            self.alerts.setItem(r, 0, QTableWidgetItem(str(row.get("ts", ""))[:19]))
            self.alerts.setItem(r, 1, QTableWidgetItem(str(row.get("severity", ""))))
            self.alerts.setItem(r, 2, QTableWidgetItem(str(row.get("rule_id", ""))))
            self.alerts.setItem(r, 3, QTableWidgetItem(str(row.get("title", ""))))
            self.alerts.setItem(r, 4, QTableWidgetItem(str(row.get("mitre_technique", ""))))

        self.events.setRowCount(0)
        for row in data.get("events", []):
            r = self.events.rowCount()
            self.events.insertRow(r)
            self.events.setItem(r, 0, QTableWidgetItem(str(row.get("ts", ""))[:19]))
            self.events.setItem(r, 1, QTableWidgetItem(str(row.get("event_type", ""))))
            self.events.setItem(r, 2, QTableWidgetItem(str(row.get("source", ""))))
            msg = row.get("message") or ""
            if row.get("metric_name"):
                msg = f"{row.get('metric_name')}={row.get('metric_value')} {msg}"
            if row.get("process_name"):
                msg = f"{row.get('process_name')} {msg}"
            self.events.setItem(r, 3, QTableWidgetItem(str(msg)[:160]))

    def _on_fail(self, message: str) -> None:
        self.collect_btn.setEnabled(True)
        QMessageBox.critical(self, "Detection error", message)
        self.status_message.emit("Detection error")
