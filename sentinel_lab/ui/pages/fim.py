"""File Integrity Monitor page."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.services import backend
from sentinel_lab.services.backend import FimMonitorSession
from sentinel_lab.services.paths import load_settings
from sentinel_lab.ui.widgets import section_title
from sentinel_lab.ui.workers import run_in_thread


class FimPage(QWidget):
    status_message = Signal(str)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state
        if "fim_session" not in self.app_state:
            self.app_state["fim_session"] = FimMonitorSession()

        settings = load_settings()
        paths = backend.db_paths_from_settings(settings)

        root = QVBoxLayout(self)
        root.addWidget(section_title("File Integrity Monitor"))

        row1 = QHBoxLayout()
        self.watch = QLineEdit(settings.get("fim_watch_dir") or paths["fim_watch_dir"])
        browse_w = QPushButton("Browse…")
        browse_w.clicked.connect(self._browse_watch)
        row1.addWidget(QLabel("Watch folder"))
        row1.addWidget(self.watch, 1)
        row1.addWidget(browse_w)
        root.addLayout(row1)

        row2 = QHBoxLayout()
        self.db = QLineEdit(paths["fim_db"])
        browse_d = QPushButton("Browse…")
        browse_d.clicked.connect(self._browse_db)
        row2.addWidget(QLabel("Database"))
        row2.addWidget(self.db, 1)
        row2.addWidget(browse_d)
        root.addLayout(row2)

        btns = QHBoxLayout()
        self.init_btn = QPushButton("Init Baseline")
        self.start_btn = QPushButton("Start Monitor")
        self.start_btn.setObjectName("Primary")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("Danger")
        self.verify_btn = QPushButton("Verify")
        self.export_btn = QPushButton("Export Report")
        for b, slot in (
            (self.init_btn, self.init_baseline),
            (self.start_btn, self.start_monitor),
            (self.stop_btn, self.stop_monitor),
            (self.verify_btn, self.verify),
            (self.export_btn, self.export_report),
        ):
            b.clicked.connect(slot)
            btns.addWidget(b)
        btns.addStretch()
        root.addLayout(btns)

        self.status = QLabel("Status: STOPPED")
        self.status.setObjectName("Muted")
        root.addWidget(self.status)

        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search events…")
        self.search.textChanged.connect(self.reload_events)
        search_row.addWidget(QLabel("Search"))
        search_row.addWidget(self.search, 1)
        root.addLayout(search_row)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Time", "Type", "Path", "Detail"])
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table)

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self.reload_events)

    def _browse_watch(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select folder to monitor")
        if path:
            self.watch.setText(path)

    def _browse_db(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "FIM database", self.db.text(), "SQLite (*.db)")
        if path:
            self.db.setText(path)

    def init_baseline(self) -> None:
        self.init_btn.setEnabled(False)
        watch, db = self.watch.text().strip(), self.db.text().strip()

        def work():
            return backend.fim_init(watch, db)

        run_in_thread(self, work, self._on_init_done, self._on_fail)

    def _on_init_done(self, result: object) -> None:
        self.init_btn.setEnabled(True)
        assert isinstance(result, dict)
        self.status.setText(f"Baseline ready — files hashed: {result.get('files_hashed')}")
        self.reload_events()
        self.status_message.emit("FIM baseline initialized")

    def start_monitor(self) -> None:
        session: FimMonitorSession = self.app_state["fim_session"]
        try:
            session.start(self.watch.text().strip(), self.db.text().strip(), init_baseline=False)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Monitor failed", str(exc))
            return
        self.status.setText(f"Status: RUNNING — {self.watch.text().strip()}")
        self._timer.start()
        self.status_message.emit("FIM monitor started")

    def stop_monitor(self) -> None:
        session: FimMonitorSession = self.app_state["fim_session"]
        session.stop()
        self._timer.stop()
        self.status.setText("Status: STOPPED")
        self.reload_events()
        self.status_message.emit("FIM monitor stopped")

    def verify(self) -> None:
        def work():
            return backend.fim_verify(self.watch.text().strip(), self.db.text().strip())

        run_in_thread(self, work, self._on_verify_done, self._on_fail)

    def _on_verify_done(self, result: object) -> None:
        assert isinstance(result, dict)
        msg = (
            f"OK={result.get('ok')}  created={result.get('created')}  "
            f"modified={result.get('modified')}  deleted={result.get('deleted')}"
        )
        self.status.setText(msg)
        self.reload_events()
        self.status_message.emit("FIM verify finished")

    def export_report(self) -> None:
        settings = load_settings()
        paths = backend.fim_export_reports(
            self.db.text().strip(),
            self.watch.text().strip(),
            settings["reports_dir"],
        )
        QMessageBox.information(self, "Exported", "\n".join(f"{k}: {v}" for k, v in paths.items()))

    def reload_events(self) -> None:
        q = self.search.text().strip().lower()
        events = backend.fim_events(self.db.text().strip(), limit=300)
        self.table.setRowCount(0)
        for ev in events:
            blob = f"{ev.get('event_type','')} {ev.get('path','')} {ev.get('detail','')}".lower()
            if q and q not in blob:
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(ev.get("ts", ""))[:19]))
            self.table.setItem(r, 1, QTableWidgetItem(str(ev.get("event_type", ""))))
            self.table.setItem(r, 2, QTableWidgetItem(str(ev.get("path", ""))))
            self.table.setItem(r, 3, QTableWidgetItem(str(ev.get("detail", ""))[:160]))

        session: FimMonitorSession = self.app_state["fim_session"]
        counts = backend.fim_counts(self.db.text().strip())
        state = "RUNNING" if session.running else "STOPPED"
        if not self.status.text().startswith("OK=") and "Baseline ready" not in self.status.text():
            self.status.setText(
                f"Status: {state}  |  baseline={counts.get('baseline_files', 0)}  "
                f"events={counts.get('events', 0)}  alerts={counts.get('alerts', 0)}"
            )

    def _on_fail(self, message: str) -> None:
        self.init_btn.setEnabled(True)
        QMessageBox.critical(self, "FIM error", message)
        self.status_message.emit("FIM error")
