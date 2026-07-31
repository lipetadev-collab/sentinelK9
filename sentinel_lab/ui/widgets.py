"""Shared UI helpers."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


def make_card(title: str, body: str = "—") -> tuple[QFrame, QLabel, QLabel]:
    card = QFrame()
    card.setObjectName("Card")
    layout = QVBoxLayout(card)
    title_lbl = QLabel(title)
    title_lbl.setObjectName("Muted")
    value_lbl = QLabel(body)
    value_lbl.setObjectName("Metric")
    value_lbl.setWordWrap(True)
    layout.addWidget(title_lbl)
    layout.addWidget(value_lbl)
    layout.addStretch()
    return card, title_lbl, value_lbl


def section_title(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("PageTitle")
    return lbl
