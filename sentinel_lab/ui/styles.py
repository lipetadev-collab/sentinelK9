"""Matrix / neon-green command-center theme for SentinelK9."""

APP_QSS = """
* {
    outline: none;
}
QWidget {
    background-color: #000000;
    color: #00ff66;
    font-family: "Cascadia Mono", "Consolas", "Courier New", monospace;
    font-size: 12px;
}
QMainWindow, QDialog, QStatusBar {
    background-color: #000000;
    color: #00ff66;
}
QFrame#Sidebar {
    background-color: #001a0d;
    border-right: 1px solid #00ff66;
}
QLabel#Brand {
    color: #00ff66;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 2px;
    padding: 14px 10px 6px 10px;
}
QLabel#PageTitle {
    font-size: 14px;
    font-weight: 700;
    color: #00ff66;
    letter-spacing: 1px;
}
QLabel#PanelTitle {
    color: #00ff66;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 1px;
    padding: 2px 0;
}
QLabel#Muted {
    color: #00aa44;
}
QLabel#Metric {
    color: #00ff66;
    font-size: 26px;
    font-weight: 700;
}
QFrame#Panel {
    background-color: #000000;
    border: 1px solid #00ff66;
}
QFrame#Card {
    background-color: #001408;
    border: 1px solid #00ff66;
}
QPushButton {
    background-color: #001a0d;
    border: 1px solid #00ff66;
    border-radius: 0px;
    padding: 7px 12px;
    color: #00ff66;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #00331a;
    color: #b8ffd0;
}
QPushButton:pressed {
    background-color: #00ff66;
    color: #000000;
}
QPushButton#Primary {
    background-color: #00331a;
    border: 1px solid #00ff66;
}
QPushButton#Danger {
    background-color: #1a0000;
    border: 1px solid #ff3333;
    color: #ff6666;
}
QPushButton#NavButton {
    text-align: left;
    padding: 9px 12px;
    border: none;
    border-bottom: 1px solid #00331a;
    background: transparent;
    color: #00aa44;
}
QPushButton#NavButton:hover {
    background-color: #002214;
    color: #00ff66;
}
QPushButton#NavButton[active="true"] {
    background-color: #00331a;
    color: #00ff66;
    border-left: 3px solid #00ff66;
}
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {
    background-color: #000000;
    border: 1px solid #00ff66;
    border-radius: 0px;
    padding: 5px 7px;
    color: #00ff66;
    selection-background-color: #00ff66;
    selection-color: #000000;
}
QTableWidget, QTableView {
    background-color: #000000;
    alternate-background-color: #001408;
    gridline-color: #00331a;
    border: 1px solid #00ff66;
    border-radius: 0px;
    color: #00ff66;
}
QHeaderView::section {
    background-color: #001a0d;
    color: #00ff66;
    padding: 4px;
    border: none;
    border-right: 1px solid #00331a;
    border-bottom: 1px solid #00ff66;
    font-weight: 700;
}
QProgressBar {
    border: 1px solid #00ff66;
    border-radius: 0px;
    text-align: center;
    background: #000000;
    color: #00ff66;
    max-height: 14px;
}
QProgressBar::chunk {
    background-color: #00ff66;
}
QCheckBox {
    color: #00ff66;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #00ff66;
    background: #000000;
}
QCheckBox::indicator:checked {
    background: #00ff66;
}
QStatusBar {
    background: #001a0d;
    color: #00aa44;
    border-top: 1px solid #00ff66;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background: #000000;
    border: 1px solid #00331a;
    width: 10px;
    height: 10px;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #00aa44;
}
QGroupBox {
    border: 1px solid #00ff66;
    margin-top: 10px;
    padding-top: 8px;
    color: #00ff66;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 8px;
    padding: 0 4px;
    color: #00ff66;
}
QTabWidget::pane {
    border: 1px solid #00ff66;
}
QTabBar::tab {
    background: #001a0d;
    color: #00aa44;
    border: 1px solid #00ff66;
    padding: 6px 10px;
}
QTabBar::tab:selected {
    background: #00331a;
    color: #00ff66;
}
"""
