"""Settings page."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from sentinel_lab.services.paths import default_config, load_settings, save_settings
from sentinel_lab.ui.widgets import section_title


class SettingsPage(QWidget):
    status_message = Signal(str)
    settings_saved = Signal(dict)

    def __init__(self, app_state: dict, parent=None) -> None:
        super().__init__(parent)
        self.app_state = app_state
        settings = load_settings()

        root = QVBoxLayout(self)
        root.addWidget(section_title("Settings"))

        form = QFormLayout()
        self.data_dir = QLineEdit(settings["data_dir"])
        self.reports_dir = QLineEdit(settings["reports_dir"])
        self.rules_dir = QLineEdit(settings["rules_dir"])
        self.fim_watch = QLineEdit(settings.get("fim_watch_dir", ""))
        form.addRow("Data directory", self._with_browse(self.data_dir, directory=True))
        form.addRow("Reports directory", self._with_browse(self.reports_dir, directory=True))
        form.addRow("Detection rules", self._with_browse(self.rules_dir, directory=True))
        form.addRow("Default FIM folder", self._with_browse(self.fim_watch, directory=True))
        root.addLayout(form)

        self.confirm = QCheckBox("Confirm before starting network scans")
        self.confirm.setChecked(bool(settings.get("confirm_scans", True)))
        root.addWidget(self.confirm)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Theme"))
        self.theme = QComboBox()
        self.theme.addItems(["dark_cyber", "high_contrast"])
        self.theme.setCurrentText(settings.get("theme", "dark_cyber"))
        theme_row.addWidget(self.theme)
        theme_row.addStretch()
        root.addLayout(theme_row)

        about = QLabel(
            "SentinelK9 1.0 — defensive security command center.\n"
            "Network Scanner · FIM · Telemetry · Detection Lab\n"
            "Backends are reused without rewrite."
        )
        about.setObjectName("Muted")
        about.setWordWrap(True)
        root.addWidget(about)

        btns = QHBoxLayout()
        save = QPushButton("Save Settings")
        save.setObjectName("Primary")
        reset = QPushButton("Reset Defaults")
        save.clicked.connect(self.save)
        reset.clicked.connect(self.reset)
        btns.addWidget(save)
        btns.addWidget(reset)
        btns.addStretch()
        root.addLayout(btns)
        root.addStretch()

    def _with_browse(self, edit: QLineEdit, directory: bool = True) -> QWidget:
        wrap = QWidget()
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        btn = QPushButton("Browse…")

        def browse() -> None:
            if directory:
                path = QFileDialog.getExistingDirectory(self, "Select folder", edit.text())
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Select file", edit.text())
            if path:
                edit.setText(path)

        btn.clicked.connect(browse)
        layout.addWidget(edit, 1)
        layout.addWidget(btn)
        return wrap

    def save(self) -> None:
        settings = {
            "data_dir": self.data_dir.text().strip(),
            "reports_dir": self.reports_dir.text().strip(),
            "rules_dir": self.rules_dir.text().strip(),
            "fim_watch_dir": self.fim_watch.text().strip(),
            "confirm_scans": self.confirm.isChecked(),
            "theme": self.theme.currentText(),
            "telemetry_interval_ms": 5000,
        }
        path = save_settings(settings)
        self.settings_saved.emit(settings)
        QMessageBox.information(self, "Saved", f"Settings written to:\n{path}")
        self.status_message.emit("Settings saved")

    def reset(self) -> None:
        cfg = default_config()
        self.data_dir.setText(cfg["data_dir"])
        self.reports_dir.setText(cfg["reports_dir"])
        self.rules_dir.setText(cfg["rules_dir"])
        self.fim_watch.setText(cfg["fim_watch_dir"])
        self.confirm.setChecked(True)
        self.theme.setCurrentText("dark_cyber")
        self.status_message.emit("Defaults restored (not saved yet)")
