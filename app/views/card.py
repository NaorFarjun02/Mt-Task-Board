"""A task card: description, status pill, opened-on date — draggable between
columns, clickable to edit."""
from __future__ import annotations

from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QDrag, QMouseEvent, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QVBoxLayout

from ..models import Task, format_date
from ..theme import Theme, mono, serif
from .common import effect_opacity, status_tag

TASK_MIME = "application/x-taskboard-id"


class TaskCard(QFrame):
    clicked = Signal(int)

    def __init__(self, task: Task, theme: Theme) -> None:
        super().__init__()
        self.task = task
        self._theme = theme
        self._press_at: QPoint | None = None
        self._dragging = False

        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        background, foreground = theme.tags.get(task.status, theme.tags["open"])
        edge = "dashed" if task.status == "stuck" else "solid"
        # The design puts its accent on border-inline-end, which is the left edge
        # of the card in an RTL page. Qt stylesheet borders are physical — measured,
        # not mirrored — so border-left is literally the left edge.
        self.setStyleSheet(
            f"""QFrame#Card {{
                background: {theme.surface};
                border: 1px {edge} {theme.divider};
                border-left: 3px solid {foreground};
                border-radius: 2px;
            }}"""
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 14, 15, 14)
        layout.setSpacing(12)

        description = QLabel(task.description)
        description.setWordWrap(True)
        description.setFont(serif(15.5))
        description.setStyleSheet(f"color: {theme.text}; background: transparent; border: none;")
        layout.addWidget(description)

        meta = QHBoxLayout()
        meta.setContentsMargins(0, 0, 0, 0)
        meta.setSpacing(8)
        meta.addWidget(status_tag(task.status, theme))
        meta.addStretch(1)
        opened = QLabel(format_date(task.created_at))
        opened.setFont(mono(10))
        opened.setStyleSheet(f"color: {theme.text}; background: transparent; border: none;")
        effect_opacity(opened, 0.4)
        meta.addWidget(opened)
        layout.addLayout(meta)

    # ── click versus drag ──

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_at = event.pos()
            self._dragging = False

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press_at is None:
            return
        travelled = (event.pos() - self._press_at).manhattanLength()
        if travelled < QApplication.startDragDistance():
            return
        self._dragging = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

        payload = QMimeData()
        payload.setData(TASK_MIME, str(self.task.id).encode("ascii"))

        drag = QDrag(self)
        drag.setMimeData(payload)
        preview: QPixmap = self.grab()
        drag.setPixmap(preview)
        drag.setHotSpot(event.pos())
        drag.exec(Qt.DropAction.MoveAction)

        self._press_at = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        was_click = self._press_at is not None and not self._dragging
        self._press_at = None
        if was_click and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.task.id)
