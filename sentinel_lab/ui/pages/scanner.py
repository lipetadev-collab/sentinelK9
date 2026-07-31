"""Network Scanner page — calls discovery.pipeline.run_scan."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.services import backend
from sentinel_lab.services.paths import load_settings
from sentinel_lab.ui.widgets import section_title
from sentinel_lab.ui.workers import run_in_thread


class ScannerPage(QWidget):
    status_message = Signal(str)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state
        self._inventory = None
        self._thread = None

        root = QVBoxLayout(self)
        root.addWidget(section_title("Network Scanner"))

        form = QHBoxLayout()
        self.target = QLineEdit("127.0.0.1")
        self.ports = QLineEdit("135,445,80,443,22")
        self.workers = QSpinBox()
        self.workers.setRange(1, 64)
        self.workers.setValue(8)
        form.addWidget(QLabel("Target"))
        form.addWidget(self.target, 2)
        form.addWidget(QLabel("Ports"))
        form.addWidget(self.ports, 2)
        form.addWidget(QLabel("Workers"))
        form.addWidget(self.workers)
        root.addLayout(form)

        opts = QHBoxLayout()
        self.skip_ping = QCheckBox("Skip ping")
        self.skip_ping.setChecked(True)
        self.banners = QCheckBox("Grab banners")
        self.banners.setChecked(True)
        opts.addWidget(self.skip_ping)
        opts.addWidget(self.banners)
        opts.addStretch()
        root.addLayout(opts)

        btns = QHBoxLayout()
        self.start_btn = QPushButton("Start Scan")
        self.start_btn.setObjectName("Primary")
        self.export_btn = QPushButton("Export Reports")
        self.start_btn.clicked.connect(self.start_scan)
        self.export_btn.clicked.connect(self.export_reports)
        btns.addWidget(self.start_btn)
        btns.addWidget(self.export_btn)
        btns.addStretch()
        root.addLayout(btns)

        self.log = QLabel("Ready.")
        self.log.setObjectName("Muted")
        root.addWidget(self.log)

        self.hosts = QTableWidget(0, 4)
        self.hosts.setHorizontalHeaderLabels(["IP", "Alive", "Open ports", "Services"])
        self.hosts.horizontalHeader().setStretchLastSection(True)
        self.hosts.itemSelectionChanged.connect(self.show_detail)
        root.addWidget(self.hosts)

        self.detail = QTableWidget(0, 4)
        self.detail.setHorizontalHeaderLabels(["Port", "Service", "Product", "Banner"])
        self.detail.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.detail)

    def start_scan(self) -> None:
        settings = load_settings()
        if settings.get("confirm_scans", True):
            ok = QMessageBox.question(
                self,
                "Confirm scan",
                f"Scan only networks you own.\n\nTarget: {self.target.text().strip()}\nContinue?",
            )
            if ok != QMessageBox.StandardButton.Yes:
                return

        try:
            ports = backend.parse_ports(self.ports.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid ports", str(exc))
            return

        self.start_btn.setEnabled(False)
        self.log.setText("Scanning… (UI stays responsive via background worker)")
        self.status_message.emit("Network scan started")

        def work():
            return backend.run_network_scan(
                target=self.target.text().strip(),
                ports=ports,
                skip_ping=self.skip_ping.isChecked(),
                grab_banners=self.banners.isChecked(),
                workers=self.workers.value(),
                progress=False,
            )

        self._thread, _ = run_in_thread(self, work, self._on_done, self._on_fail)

    def _on_done(self, inventory: object) -> None:
        self.start_btn.setEnabled(True)
        assert isinstance(inventory, dict)
        self._inventory = inventory
        summary = inventory.get("summary", {})
        self.app_state["last_scan"] = {
            "alive": summary.get("alive_hosts", 0),
            "open_ports": summary.get("open_ports_total", 0),
            "target": inventory.get("target"),
        }
        self.hosts.setRowCount(0)
        for host in inventory.get("hosts", []):
            r = self.hosts.rowCount()
            self.hosts.insertRow(r)
            services = host.get("services") or []
            ports = ",".join(str(s.get("port")) for s in services)
            names = ",".join(str(s.get("service")) for s in services)
            self.hosts.setItem(r, 0, QTableWidgetItem(str(host.get("ip", ""))))
            self.hosts.setItem(r, 1, QTableWidgetItem("yes" if host.get("alive") else "no"))
            self.hosts.setItem(r, 2, QTableWidgetItem(ports))
            self.hosts.setItem(r, 3, QTableWidgetItem(names))
        self._hosts = inventory.get("hosts", [])
        self.log.setText(
            f"Done. Alive={summary.get('alive_hosts')}  "
            f"Open ports={summary.get('open_ports_total')}"
        )
        self.status_message.emit("Network scan finished")

    def _on_fail(self, message: str) -> None:
        self.start_btn.setEnabled(True)
        self.log.setText(f"Error: {message}")
        QMessageBox.critical(self, "Scan failed", message)
        self.status_message.emit("Network scan failed")

    def show_detail(self) -> None:
        rows = self.hosts.selectionModel().selectedRows()
        if not rows or not getattr(self, "_hosts", None):
            return
        idx = rows[0].row()
        if idx >= len(self._hosts):
            return
        host = self._hosts[idx]
        self.detail.setRowCount(0)
        for svc in host.get("services") or []:
            r = self.detail.rowCount()
            self.detail.insertRow(r)
            self.detail.setItem(r, 0, QTableWidgetItem(str(svc.get("port", ""))))
            self.detail.setItem(r, 1, QTableWidgetItem(str(svc.get("service", ""))))
            self.detail.setItem(r, 2, QTableWidgetItem(str(svc.get("product_hint", ""))))
            self.detail.setItem(r, 3, QTableWidgetItem(str(svc.get("banner", ""))[:120]))

    def export_reports(self) -> None:
        if not self._inventory:
            QMessageBox.information(self, "Export", "Run a scan first.")
            return
        settings = load_settings()
        paths = backend.export_scan_reports(
            self._inventory,
            settings["reports_dir"],
            basename="sentinelk9_scan",
        )
        QMessageBox.information(
            self,
            "Exported",
            "\n".join(f"{k}: {v}" for k, v in paths.items()),
        )
        self.status_message.emit("Scan reports exported")
