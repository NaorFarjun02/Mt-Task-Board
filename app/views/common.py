"""Small building blocks shared by the screens."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QSizePolicy, QWidget

from ..models import label_of
from ..theme import Theme, mono, serif


def leading_row(widget: QWidget) -> QHBoxLayout:
    """Place a widget on the layout's leading edge — the right, in this RTL app.

    Qt mirrors alignment flags for widget placement (AlignRight lands a widget on
    the visual left under RightToLeft), so a stretch says the intent unambiguously.
    """
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(widget)
    row.addStretch(1)
    return row


def effect_opacity(widget: QWidget, value: float) -> None:
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(value)
    widget.setGraphicsEffect(effect)


def kicker(text: str, theme: Theme, *, size: float = 10, spacing: float = 0.22, muted: bool = False) -> QLabel:
    """The tracked-out monospace eyebrow the design puts above every section."""
    label = QLabel(text)
    label.setFont(mono(size, spacing=spacing))
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
    label.setStyleSheet(f"color: {theme.text if muted else theme.accent}; background: transparent;")
    if muted:
        effect_opacity(label, 0.5)
    return label


def muted_label(text: str, theme: Theme, *, size: float = 13, opacity: float = 0.5, monospace: bool = False) -> QLabel:
    label = QLabel(text)
    label.setFont(mono(size) if monospace else serif(size))
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop)
    label.setStyleSheet(f"color: {theme.text}; background: transparent;")
    effect_opacity(label, opacity)
    return label


def status_tag(status: str, theme: Theme) -> QLabel:
    """The pill carrying a task's status, in that status' colour pair."""
    background, foreground = theme.tags.get(status, theme.tags["open"])
    label = QLabel(label_of(status))
    label.setFont(mono(10.5, spacing=0.06))
    label.setStyleSheet(
        f"background: {background}; color: {foreground}; border-radius: 1px; padding: 3px 9px;"
    )
    label.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return label


def divider(theme: Theme) -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background: {theme.divider}; border: none;")
    return line


class ColumnHeader(QWidget):
    """Dot, Hebrew title, and the live count pinned to the far edge."""

    def __init__(self, title: str, dot_color: str, theme: Theme) -> None:
        super().__init__()
        self._theme = theme
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(10)

        dot = QFrame()
        dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background: {dot_color}; border: none;")
        layout.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)

        heading = QLabel(title)
        heading.setFont(serif(13, weight=QFont.Weight.Bold, spacing=0.14))
        heading.setStyleSheet(f"color: {theme.text}; background: transparent;")
        layout.addWidget(heading, 0, Qt.AlignmentFlag.AlignVCenter)

        layout.addStretch(1)
        self.count = QLabel("0")
        self.count.setFont(mono(11))
        self.count.setStyleSheet(f"color: {theme.text}; background: transparent;")
        effect_opacity(self.count, 0.45)
        layout.addWidget(self.count, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_count(self, value: int) -> None:
        self.count.setText(str(value))
