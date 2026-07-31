"""Telemetry page — live metrics from telemetry.collectors."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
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
from sentinel_lab.ui.widgets import make_card, section_title
from sentinel_lab.ui.workers import run_in_thread


def _fmt_bytes(n: float | int | None) -> str:
    if n is None:
        return "—"
    units = ["B", "KB", "MB", "GB", "TB"]
    v = float(n)
    i = 0
    while v >= 1024 and i < len(units) - 1:
        v /= 1024
        i += 1
    return f"{v:.1f} {units[i]}"


class TelemetryPage(QWidget):
    status_message = Signal(str)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state
        self._busy = False

        root = QVBoxLayout(self)
        root.addWidget(section_title("System Telemetry"))

        cards = QHBoxLayout()
        self.cpu_card, _, self.cpu_val = make_card("CPU", "—")
        self.ram_card, _, self.ram_val = make_card("RAM", "—")
        self.disk_card, _, self.disk_val = make_card("DISK", "—")
        for c in (self.cpu_card, self.ram_card, self.disk_card):
            cards.addWidget(c)
        root.addLayout(cards)

        self.net = QLabel("Network I/O: —")
        self.net.setObjectName("Muted")
        root.addWidget(self.net)

        self.host = QLabel("Host: —")
        self.host.setObjectName("Muted")
        root.addWidget(self.host)

        btns = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh Now")
        self.save_btn = QPushButton("Save Snapshot to DB")
        self.refresh_btn.clicked.connect(self.refresh)
        self.save_btn.clicked.connect(self.save_snapshot)
        btns.addWidget(self.refresh_btn)
        btns.addWidget(self.save_btn)
        btns.addStretch()
        root.addLayout(btns)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["PID", "Name", "User", "CPU%", "MEM%"])
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table)

        self._timer = QTimer(self)
        settings = load_settings()
        self._timer.setInterval(int(settings.get("telemetry_interval_ms", 5000)))
        self._timer.timeout.connect(self.refresh)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._timer.start()
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        super().hideEvent(event)

    def refresh(self) -> None:
        if self._busy:
            return
        self._busy = True

        def work():
            return backend.collect_telemetry_snapshot(process_limit=15)

        run_in_thread(self, work, self._on_snap, self._on_fail)

    def _on_snap(self, snap: object) -> None:
        self._busy = False
        assert isinstance(snap, dict)
        self.app_state["last_telemetry"] = snap
        cpu = float(snap.get("cpu", {}).get("percent_total") or 0)
        mem = float(snap.get("memory", {}).get("virtual", {}).get("percent") or 0)
        self.cpu_val.setText(f"{cpu:.1f}%")
        vm = snap.get("memory", {}).get("virtual", {})
        self.ram_val.setText(f"{mem:.1f}%\n{_fmt_bytes(vm.get('used'))} / {_fmt_bytes(vm.get('total'))}")

        disks = snap.get("disk", {}).get("partitions") or []
        if disks:
            u = disks[0].get("usage") or {}
            self.disk_val.setText(
                f"{disks[0].get('mountpoint', '?')}\n{float(u.get('percent') or 0):.1f}%"
            )
        else:
            self.disk_val.setText("—")

        n = snap.get("network_io", {}).get("total") or {}
        self.net.setText(
            f"Network I/O since boot — Sent {_fmt_bytes(n.get('bytes_sent'))}  |  "
            f"Recv {_fmt_bytes(n.get('bytes_recv'))}"
        )
        osinfo = snap.get("os", {})
        self.host.setText(
            f"Host: {osinfo.get('hostname')}  |  OS: {osinfo.get('system')} {osinfo.get('release')}"
        )

        self.table.setRowCount(0)
        for proc in snap.get("processes") or []:
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(proc.get("pid", ""))))
            self.table.setItem(r, 1, QTableWidgetItem(str(proc.get("name", ""))))
            self.table.setItem(r, 2, QTableWidgetItem(str(proc.get("username", ""))))
            self.table.setItem(r, 3, QTableWidgetItem(f"{float(proc.get('cpu_percent') or 0):.1f}"))
            self.table.setItem(r, 4, QTableWidgetItem(f"{float(proc.get('memory_percent') or 0):.1f}"))

        self.status_message.emit("Telemetry refreshed")

    def save_snapshot(self) -> None:
        snap = self.app_state.get("last_telemetry")
        if not snap:
            self.refresh()
            QMessageBox.information(self, "Telemetry", "Collecting snapshot first — click Save again after refresh.")
            return
        paths = backend.db_paths_from_settings()
        row_id = backend.save_telemetry_snapshot(snap, paths["telemetry_db"])
        QMessageBox.information(self, "Saved", f"Stored snapshot id={row_id}\n{paths['telemetry_db']}")
        self.status_message.emit("Telemetry snapshot saved")

    def _on_fail(self, message: str) -> None:
        self._busy = False
        QMessageBox.critical(self, "Telemetry error", message)
