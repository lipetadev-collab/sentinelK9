"""
Command-center Dashboard — dense neon grid inspired by the Matrix ops UI.

Maps to real SentinelK9 modules (no fake credential tables):
  top-left   process inventory (telemetry)
  top-right  detection alerts
  mid-left   system status bars
  mid-center circular gauges (CPU/RAM/DISK)
  mid-right  FIM folders + event text
  bottom     waveforms | terminal | secure lock
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.services import backend
from sentinel_lab.services.paths import load_settings
from sentinel_lab.ui.cyber_widgets import (
    CircularGauge,
    LockPanel,
    MiniDial,
    TerminalPanel,
    WaveformPanel,
)
from sentinel_lab.ui.workers import run_in_thread


def _panel(title: str) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("Panel")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(6, 4, 6, 6)
    layout.setSpacing(4)
    lbl = QLabel(title)
    lbl.setObjectName("PanelTitle")
    layout.addWidget(lbl)
    return frame, layout


class DashboardPage(QWidget):
    status_message = Signal(str)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state
        self._busy = False

        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        # Top header strip
        head = QHBoxLayout()
        title = QLabel("SENTINELK9 // COMMAND CENTER")
        title.setObjectName("PageTitle")
        self.meta = QLabel("LINK: LOCAL")
        self.meta.setObjectName("Muted")
        refresh = QPushButton("REFRESH GRID")
        refresh.clicked.connect(self.refresh)
        head.addWidget(title)
        head.addStretch()
        head.addWidget(self.meta)
        head.addWidget(refresh)
        root.addLayout(head)

        grid = QGridLayout()
        grid.setSpacing(4)
        root.addLayout(grid, 1)

        # ---- TOP LEFT: process table ----
        proc_panel, proc_l = _panel("// PROCESS MONITOR")
        self.proc_table = QTableWidget(0, 6)
        self.proc_table.setAlternatingRowColors(True)
        self.proc_table.setHorizontalHeaderLabels(
            ["PID", "COMMAND", "%CPU", "USER", "MEMORY", "STATUS"]
        )
        self.proc_table.horizontalHeader().setStretchLastSection(True)
        self.proc_table.verticalHeader().setVisible(False)
        proc_l.addWidget(self.proc_table)
        grid.addWidget(proc_panel, 0, 0, 1, 2)

        # ---- TOP RIGHT: detection alerts (NOT fake passwords) ----
        alert_panel, alert_l = _panel("// DETECTION ALERTS")
        self.alert_table = QTableWidget(0, 5)
        self.alert_table.setAlternatingRowColors(True)
        self.alert_table.setHorizontalHeaderLabels(
            ["TIME", "SEV", "RULE", "TITLE", "MITRE"]
        )
        self.alert_table.horizontalHeader().setStretchLastSection(True)
        self.alert_table.verticalHeader().setVisible(False)
        alert_l.addWidget(self.alert_table)
        grid.addWidget(alert_panel, 0, 2, 1, 2)

        # ---- MID LEFT: status bars + text ----
        status_panel, status_l = _panel("// SYSTEM STATUS")
        self.cpu_bar = QProgressBar()
        self.ram_bar = QProgressBar()
        self.disk_bar = QProgressBar()
        for bar, name in (
            (self.cpu_bar, "CPU"),
            (self.ram_bar, "RAM"),
            (self.disk_bar, "DISK"),
        ):
            bar.setRange(0, 100)
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            row.addWidget(bar, 1)
            status_l.addLayout(row)
        self.status_text = QLabel("System Status: initializing…")
        self.status_text.setObjectName("Muted")
        self.status_text.setWordWrap(True)
        status_l.addWidget(self.status_text)
        grid.addWidget(status_panel, 1, 0, 1, 1)

        # ---- MID CENTER: gauges ----
        gauge_panel, gauge_l = _panel("// TELEMETRY GAUGES")
        gauges = QHBoxLayout()
        self.g_cpu = CircularGauge("CPU")
        self.g_ram = CircularGauge("RAM")
        self.g_disk = CircularGauge("DISK")
        for g in (self.g_cpu, self.g_ram, self.g_disk):
            gauges.addWidget(g)
        gauge_l.addLayout(gauges)
        dials = QHBoxLayout()
        self.dials = [MiniDial() for _ in range(6)]
        for d in self.dials:
            dials.addWidget(d)
        gauge_l.addLayout(dials)
        grid.addWidget(gauge_panel, 1, 1, 1, 2)

        # ---- MID RIGHT: FIM file manager style ----
        fim_panel, fim_l = _panel("// FILE INTEGRITY")
        self.fim_folders = QLabel("Watch targets:\n—")
        self.fim_folders.setObjectName("Muted")
        self.fim_folders.setWordWrap(True)
        self.fim_log = QTextEdit()
        self.fim_log.setReadOnly(True)
        fim_l.addWidget(self.fim_folders)
        fim_l.addWidget(self.fim_log, 1)
        grid.addWidget(fim_panel, 1, 3, 1, 1)

        # ---- BOTTOM: waveform | terminal | lock ----
        wave_panel, wave_l = _panel("// SIGNAL TRACE")
        self.wave = WaveformPanel(lanes=4)
        wave_l.addWidget(self.wave)
        grid.addWidget(wave_panel, 2, 0, 1, 1)

        self.terminal = TerminalPanel()
        grid.addWidget(self.terminal, 2, 1, 1, 2)

        lock_panel, lock_l = _panel("// SECURITY STATE")
        self.lock = LockPanel()
        lock_l.addWidget(self.lock, 1)
        grid.addWidget(lock_panel, 2, 3, 1, 1)

        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 3)
        grid.setRowStretch(2, 2)
        grid.setColumnStretch(0, 2)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 2)
        grid.setColumnStretch(3, 2)

        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self.refresh)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._timer.start()
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        super().hideEvent(event)

    def shutdown(self) -> None:
        """Stop background timers (called on app exit)."""
        self._timer.stop()
        if hasattr(self, "wave") and hasattr(self.wave, "_timer"):
            self.wave._timer.stop()
        if hasattr(self, "lock") and hasattr(self.lock, "stop"):
            self.lock.stop()


    def refresh(self) -> None:
        if self._busy:
            return
        self._busy = True
        self.terminal.log("Refreshing command grid…")

        def work():
            settings = load_settings()
            paths = backend.db_paths_from_settings(settings)
            snap = backend.collect_telemetry_snapshot(process_limit=18)
            host = backend.host_summary()
            det = backend.detection_summary(paths["detection_db"])
            fim_counts = backend.fim_counts(paths["fim_db"])
            fim_events = backend.fim_events(paths["fim_db"], limit=12)
            return {
                "snap": snap,
                "host": host,
                "det": det,
                "fim_counts": fim_counts,
                "fim_events": fim_events,
                "watch": paths.get("fim_watch_dir") or settings.get("fim_watch_dir", ""),
            }

        run_in_thread(self, work, self._on_data, self._on_fail)

    def _on_data(self, data: object) -> None:
        self._busy = False
        assert isinstance(data, dict)
        snap = data["snap"]
        self.app_state["last_telemetry"] = snap

        cpu = float(snap.get("cpu", {}).get("percent_total") or 0)
        mem = float(snap.get("memory", {}).get("virtual", {}).get("percent") or 0)
        disks = snap.get("disk", {}).get("partitions") or []
        disk = float((disks[0].get("usage") or {}).get("percent") or 0) if disks else 0.0

        self.cpu_bar.setValue(int(cpu))
        self.ram_bar.setValue(int(mem))
        self.disk_bar.setValue(int(disk))
        self.g_cpu.set_value(cpu)
        self.g_ram.set_value(mem)
        self.g_disk.set_value(disk)

        net = snap.get("network_io", {}).get("total") or {}
        for i, d in enumerate(self.dials):
            vals = [
                cpu,
                mem,
                disk,
                float(net.get("packets_sent") or 0) % 100,
                float(net.get("packets_recv") or 0) % 100,
                float(len(snap.get("processes") or [])),
            ]
            d.set_value(vals[i] if i < len(vals) else 0)

        self.wave.push([cpu, mem, disk, min(100.0, (net.get("bytes_recv") or 0) % 10_000_000 / 100_000)])

        host = data["host"]
        ips = ", ".join(host.get("local_ips") or []) or "127.0.0.1"
        self.meta.setText(f"HOST {host.get('hostname')} | IPS {ips}")
        self.status_text.setText(
            "System Status: All modules are operational and secure.\n"
            f"CPU usage: {cpu:.0f}%\n"
            f"RAM usage: {mem:.0f}%\n"
            f"Disk usage: {disk:.0f}%\n"
            f"Network bytes recv: {net.get('bytes_recv', 0)}"
        )

        # Processes
        self.proc_table.setRowCount(0)
        for proc in snap.get("processes") or []:
            r = self.proc_table.rowCount()
            self.proc_table.insertRow(r)
            vals = [
                str(proc.get("pid", "")),
                str(proc.get("name", "")),
                f"{float(proc.get('cpu_percent') or 0):.1f}",
                str(proc.get("username", "")),
                f"{float(proc.get('memory_percent') or 0):.1f}",
                str(proc.get("status", "run")),
            ]
            for c, v in enumerate(vals):
                self.proc_table.setItem(r, c, QTableWidgetItem(v))

        # Alerts
        self.alert_table.setRowCount(0)
        for row in (data["det"].get("alerts") or [])[:25]:
            r = self.alert_table.rowCount()
            self.alert_table.insertRow(r)
            vals = [
                str(row.get("ts", ""))[:19],
                str(row.get("severity", "")),
                str(row.get("rule_id", "")),
                str(row.get("title", "")),
                str(row.get("mitre_technique", "")),
            ]
            for c, v in enumerate(vals):
                self.alert_table.setItem(r, c, QTableWidgetItem(v))

        # FIM
        watch = data.get("watch") or "—"
        fc = data["fim_counts"]
        self.fim_folders.setText(
            f"Watch: {watch}\n"
            f"Baseline files: {fc.get('baseline_files', 0)}\n"
            f"Events: {fc.get('events', 0)} | Alerts: {fc.get('alerts', 0)}"
        )
        lines = []
        for ev in data.get("fim_events") or []:
            lines.append(
                f"{str(ev.get('ts', ''))[:19]}  {ev.get('event_type')}  "
                f"{ev.get('path')}  {ev.get('detail', '')}"
            )
        self.fim_log.setPlainText("\n".join(lines) if lines else "No FIM events yet.")

        open_alerts = int((data["det"].get("counts") or {}).get("open_alerts") or 0)
        self.lock.set_secure(open_alerts == 0)
        self.terminal.log(
            f"grid ok | cpu={cpu:.1f} ram={mem:.1f} disk={disk:.1f} open_alerts={open_alerts}"
        )
        self.status_message.emit("Command center refreshed")

    def _on_fail(self, message: str) -> None:
        self._busy = False
        self.terminal.log(f"ERROR: {message}")
        self.status_message.emit("Dashboard refresh failed")
