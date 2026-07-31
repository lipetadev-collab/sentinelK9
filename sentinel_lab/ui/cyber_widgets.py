"""Custom painted cyber widgets (gauges, waveforms, lock, terminal)."""

from __future__ import annotations

import math
import random
from collections import deque

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QPlainTextEdit, QVBoxLayout, QWidget


GREEN = QColor("#00ff66")
DIM = QColor("#00aa44")
DARK = QColor("#001408")


class CircularGauge(QWidget):
    """Neon circular gauge like the reference command-center dials."""

    def __init__(self, title: str = "CPU", parent=None) -> None:
        super().__init__(parent)
        self.title = title
        self.value = 0.0
        self.setMinimumSize(140, 140)

    def set_value(self, value: float) -> None:
        self.value = max(0.0, min(100.0, float(value)))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        painter.translate(self.width() / 2, self.height() / 2)

        # Outer ring
        pen = QPen(GREEN)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawEllipse(QRectF(-side * 0.42, -side * 0.42, side * 0.84, side * 0.84))

        # Tick marks
        for i in range(0, 360, 15):
            ang = math.radians(i)
            r1, r2 = side * 0.34, side * 0.40
            painter.drawLine(
                int(r1 * math.cos(ang)),
                int(r1 * math.sin(ang)),
                int(r2 * math.cos(ang)),
                int(r2 * math.sin(ang)),
            )

        # Value arc (270 deg sweep from -135)
        pen.setWidth(6)
        painter.setPen(pen)
        span = int(-270 * (self.value / 100.0))
        painter.drawArc(
            QRectF(-side * 0.30, -side * 0.30, side * 0.60, side * 0.60),
            135 * 16,
            span * 16,
        )

        # Center text
        painter.setPen(GREEN)
        font = QFont("Consolas", 14, QFont.Weight.Bold)
        painter.setFont(font)
        text = f"{self.value:.0f}%"
        painter.drawText(QRectF(-40, -12, 80, 24), Qt.AlignmentFlag.AlignCenter, text)
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(DIM)
        painter.drawText(QRectF(-50, 14, 100, 18), Qt.AlignmentFlag.AlignCenter, self.title)


class MiniDial(QWidget):
    def __init__(self, label: str = "", parent=None) -> None:
        super().__init__(parent)
        self.label = label
        self.value = 0.0
        self.setFixedSize(46, 46)

    def set_value(self, value: float) -> None:
        self.value = float(value)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(GREEN, 1))
        p.drawEllipse(3, 3, 40, 40)
        p.setPen(GREEN)
        p.setFont(QFont("Consolas", 7, QFont.Weight.Bold))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{self.value:.0f}")


class WaveformPanel(QWidget):
    """Oscilloscope-style scrolling waveform lanes."""

    def __init__(self, lanes: int = 4, parent=None) -> None:
        super().__init__(parent)
        self.lanes = lanes
        self.buffers = [deque([0.0] * 80, maxlen=80) for _ in range(lanes)]
        self.setMinimumHeight(120)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(120)
        self._seed = 20.0

    def push(self, values: list[float]) -> None:
        for i, val in enumerate(values[: self.lanes]):
            self.buffers[i].append(float(val))
        self.update()

    def _tick(self) -> None:
        # Gentle idle motion so the panel feels alive between refreshes
        base = self._seed
        idle = [max(0.0, min(100.0, base + random.uniform(-8, 8) * (i + 1) * 0.15)) for i in range(self.lanes)]
        # Don't overwrite if recently pushed — still animate slightly
        for i, buf in enumerate(self.buffers):
            last = buf[-1] if buf else 0
            buf.append(max(0.0, min(100.0, last * 0.92 + idle[i] * 0.08)))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        p.setPen(QPen(GREEN, 1))
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)
        h = self.height() / max(1, self.lanes)
        for i, buf in enumerate(self.buffers):
            y0 = i * h
            p.setPen(QPen(DIM, 1, Qt.PenStyle.DotLine))
            p.drawLine(0, int(y0 + h), self.width(), int(y0 + h))
            p.setPen(QPen(GREEN, 1))
            pts = list(buf)
            if len(pts) < 2:
                continue
            w = self.width()
            for x in range(1, len(pts)):
                x1 = int((x - 1) * w / (len(pts) - 1))
                x2 = int(x * w / (len(pts) - 1))
                y1 = int(y0 + h - (pts[x - 1] / 100.0) * (h - 4) - 2)
                y2 = int(y0 + h - (pts[x] / 100.0) * (h - 4) - 2)
                p.drawLine(x1, y1, x2, y2)


class LockPanel(QWidget):
    """SECURE / LOCKED panel with binary rain aesthetic."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.secure = True
        self._bits = "01" * 200
        self._offset = 0
        self.setMinimumSize(160, 140)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._scroll)
        self._timer.start(80)

    def stop(self) -> None:
        self._timer.stop()

    def set_secure(self, secure: bool) -> None:
        self.secure = secure
        self.update()

    def _scroll(self) -> None:
        self._offset = (self._offset + 1) % 40
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        p.setPen(QPen(GREEN, 1))
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)
        p.setFont(QFont("Consolas", 8))
        p.setPen(DIM)
        for row in range(0, self.height(), 12):
            start = (row + self._offset) % len(self._bits)
            line = (self._bits[start:] + self._bits)[: self.width() // 7]
            p.drawText(6, row + 10, line)

        # Lock body
        cx, cy = self.width() // 2, self.height() // 2 - 8
        p.setPen(QPen(GREEN, 2))
        p.drawRect(cx - 18, cy - 4, 36, 28)
        p.drawArc(cx - 12, cy - 22, 24, 24, 0, 180 * 16)
        p.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        p.setPen(GREEN)
        label = "SECURE" if self.secure else "ALERT"
        p.drawText(QRectF(0, cy + 30, self.width(), 24), Qt.AlignmentFlag.AlignCenter, label)


class TerminalPanel(QFrame):
    """Read-only ops console for backend activity."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        title = QLabel("// OPS CONSOLE")
        title.setObjectName("PanelTitle")
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(500)
        layout.addWidget(title)
        layout.addWidget(self.view)
        self.log("SentinelK9 console online.")
        self.log("Awaiting operator commands...")

    def log(self, line: str) -> None:
        self.view.appendPlainText(f"> {line}")
