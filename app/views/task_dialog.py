"""The edit-task dialog — description, status, notes, the opened/closed stamps,
and delete beside save."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..models import Task, format_date
from ..theme import Theme, mono, serif
from .board import STATUS_ORDER, field, status_combo
from .common import effect_opacity


class TaskDialog(QDialog):
    """Returns Accepted after a save, and exposes `deleted` when the task was removed."""

    def __init__(self, task: Task, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.task = task
        self.deleted = False
        self.setWindowTitle("עריכת משימה")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(560)
        self.setStyleSheet(f"QDialog {{ background: {theme.surface}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        layout.addLayout(self._title_row(task, theme))

        self.description_input = QLineEdit(task.description)
        layout.addWidget(field("תיאור", self.description_input, theme))

        self.status_input = status_combo()
        self.status_input.setCurrentIndex(STATUS_ORDER.index(task.status) if task.status in STATUS_ORDER else 2)
        layout.addWidget(field("סטטוס", self.status_input, theme))

        self.notes_input = QTextEdit(task.notes or "")
        self.notes_input.setMinimumHeight(96)
        layout.addWidget(field("הערות", self.notes_input, theme))

        layout.addLayout(self._stamps_row(task, theme))
        layout.addSpacing(4)
        layout.addLayout(self._actions_row(theme))

    def _title_row(self, task: Task, theme: Theme) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)
        title = QLabel("עריכת משימה")
        title.setFont(serif(20, weight=QFont.Weight.Bold))
        title.setStyleSheet(f"color: {theme.text}; background: transparent;")
        row.addWidget(title, 0, Qt.AlignmentFlag.AlignBaseline)
        row.addStretch(1)

        identifier = QLabel(f"TASK-{task.id:04d}")
        identifier.setFont(mono(10.5))
        identifier.setStyleSheet(f"color: {theme.text}; background: transparent;")
        effect_opacity(identifier, 0.45)
        row.addWidget(identifier, 0, Qt.AlignmentFlag.AlignBaseline)
        return row

    def _stamps_row(self, task: Task, theme: Theme) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(34)
        for caption, value in (("OPENED", task.created_at), ("CLOSED", task.closed_at)):
            block = QVBoxLayout()
            block.setSpacing(4)
            head = QLabel(caption)
            head.setFont(mono(9.5, spacing=0.16))
            head.setStyleSheet(f"color: {theme.text}; background: transparent;")
            effect_opacity(head, 0.5)
            block.addWidget(head)
            stamp = QLabel(format_date(value))
            stamp.setFont(mono(13))
            stamp.setStyleSheet(f"color: {theme.text}; background: transparent;")
            block.addWidget(stamp)
            row.addLayout(block)
        row.addStretch(1)
        return row

    def _actions_row(self, theme: Theme) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)

        delete = QPushButton("מחיקה")
        delete.setProperty("variant", "danger")
        delete.clicked.connect(self._on_delete)
        row.addWidget(delete)
        row.addStretch(1)

        cancel = QPushButton("ביטול")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)

        save = QPushButton("שמירה")
        save.setProperty("variant", "primary")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        row.addWidget(save)
        return row

    def _on_delete(self) -> None:
        self.deleted = True
        self.accept()

    @property
    def values(self) -> tuple[str, str, str]:
        return (
            self.description_input.text(),
            self.notes_input.toPlainText(),
            self.status_input.currentData(),
        )
