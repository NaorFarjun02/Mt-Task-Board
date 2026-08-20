"""The board: an add row, then open / in-progress columns and the two closed
drop zones, exactly the three-column split of the artboard."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..models import STATUSES
from ..store import Store
from ..theme import Theme, mono, serif
from .card import TASK_MIME, TaskCard
from .common import ColumnHeader, divider, effect_opacity, muted_label

STATUS_ORDER = ["urgent", "important", "open", "in_progress", "stuck", "done", "cancelled"]


def field(label_text: str, widget: QWidget, theme: Theme) -> QWidget:
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    label = QLabel(label_text)
    label.setFont(serif(12))
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
    label.setStyleSheet(f"color: {theme.text}; background: transparent;")
    effect_opacity(label, 0.7)
    label.setBuddy(widget)
    layout.addWidget(label)
    layout.addWidget(widget)
    return holder


def status_combo() -> QComboBox:
    combo = QComboBox()
    for key in STATUS_ORDER:
        combo.addItem(STATUSES[key].label, key)
    return combo


class DropArea(QFrame):
    """Anything a card can be dropped on to take a new status."""

    dropped = Signal(int, str)

    def __init__(self, status: str) -> None:
        super().__init__()
        self._status = status
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasFormat(TASK_MIME):
            event.acceptProposedAction()
            self.setProperty("hot", "true")
            self._restyle()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.setProperty("hot", "false")
        self._restyle()

    def dropEvent(self, event: QDropEvent) -> None:
        payload = event.mimeData().data(TASK_MIME)
        if not payload:
            return
        self.setProperty("hot", "false")
        self._restyle()
        self.dropped.emit(int(bytes(payload).decode("ascii")), self._status)
        event.acceptProposedAction()

    def _restyle(self) -> None:
        self.style().unpolish(self)
        self.style().polish(self)


class Column(DropArea):
    """A titled stack of cards that accepts drops."""

    card_clicked = Signal(int)

    def __init__(self, title: str, dot: str, status: str, empty_text: str, theme: Theme) -> None:
        super().__init__(status)
        self._theme = theme
        self.setMinimumHeight(340)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.header = ColumnHeader(title, dot, theme)
        outer.addWidget(self.header)
        outer.addWidget(divider(theme))
        outer.addSpacing(16)

        self._cards = QVBoxLayout()
        self._cards.setContentsMargins(0, 0, 0, 0)
        self._cards.setSpacing(12)
        outer.addLayout(self._cards)

        self.empty = muted_label(empty_text, theme, size=13, opacity=0.35)
        self.empty.setContentsMargins(0, 14, 0, 14)
        outer.addWidget(self.empty)
        outer.addStretch(1)

    def set_tasks(self, tasks: list) -> None:
        while self._cards.count():
            item = self._cards.takeAt(0)
            widget = item.widget()
            if widget is not None:
                # takeAt only drops the layout item; without unparenting, the card
                # stays a visible child until deleteLater is serviced.
                widget.setParent(None)
                widget.deleteLater()
        for task in tasks:
            card = TaskCard(task, self._theme)
            card.clicked.connect(self.card_clicked)
            self._cards.addWidget(card)
        self.header.set_count(len(tasks))
        self.empty.setVisible(not tasks)


class ClosedZone(DropArea):
    """One of the two 'drop here' plates under the closed column."""

    def __init__(self, title: str, kind: str, status: str, theme: Theme) -> None:
        super().__init__(status)
        self.setObjectName("DropZone")
        self.setProperty("kind", kind)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 22, 18, 22)
        layout.setSpacing(0)

        hint = QLabel("DROP·HERE")
        hint.setFont(mono(10, spacing=0.2))
        hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        hint.setStyleSheet(f"color: {theme.text}; background: transparent; border: none;")
        effect_opacity(hint, 0.5)
        layout.addWidget(hint)

        name = QLabel(title)
        name.setFont(serif(20, weight=QFont.Weight.Bold))
        name.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        name.setStyleSheet(f"color: {theme.text}; background: transparent; border: none;")
        name.setContentsMargins(0, 6, 0, 0)
        layout.addWidget(name)

        self.count = QLabel("0 משימות")
        self.count.setFont(mono(11))
        self.count.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.count.setStyleSheet(f"color: {theme.text}; background: transparent; border: none;")
        effect_opacity(self.count, 0.45)
        self.count.setContentsMargins(0, 4, 0, 0)
        layout.addWidget(self.count)

    def set_count(self, value: int) -> None:
        self.count.setText(f"{value} משימות")


class BoardView(QWidget):
    task_opened = Signal(int)

    def __init__(self, store: Store, theme: Theme) -> None:
        super().__init__()
        self.setObjectName("Board")
        self._store = store
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_add_row())
        root.addSpacing(38)

        columns = QHBoxLayout()
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(34)

        self.open_column = Column("פתוחות", theme.dot_open, "open", "אין משימות פתוחות.", theme)
        self.progress_column = Column("בתהליך", theme.accent, "in_progress", "גרור לכאן משימה שהתחלת.", theme)
        for column in (self.open_column, self.progress_column):
            column.dropped.connect(self._on_drop)
            column.card_clicked.connect(self.task_opened)
            columns.addWidget(column, 1, Qt.AlignmentFlag.AlignTop)

        columns.addWidget(self._build_closed_column(), 1, Qt.AlignmentFlag.AlignTop)
        root.addLayout(columns)
        root.addStretch(1)

        store.changed.connect(self.refresh)
        self.refresh()

    def _build_add_row(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(14)

        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("מה צריך לעשות?")
        self.description_input.setMinimumHeight(40)
        self.description_input.returnPressed.connect(self._submit)

        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("טקסט חופשי")
        self.notes_input.setMinimumHeight(40)
        self.notes_input.returnPressed.connect(self._submit)

        self.status_input = status_combo()
        self.status_input.setCurrentIndex(STATUS_ORDER.index("open"))
        self.status_input.setMinimumHeight(40)
        self.status_input.setFixedWidth(160)

        self.add_button = QPushButton("הוספת משימה")
        self.add_button.setProperty("variant", "primary")
        self.add_button.setMinimumHeight(40)
        self.add_button.clicked.connect(self._submit)

        row.addWidget(field("תיאור המשימה", self.description_input, self._theme), 2)
        row.addWidget(field("הערות", self.notes_input, self._theme), 2)
        row.addWidget(field("סטטוס", self.status_input, self._theme), 0)
        row.addWidget(self.add_button, 0, Qt.AlignmentFlag.AlignBottom)
        return holder

    def _build_closed_column(self) -> QWidget:
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.closed_header = ColumnHeader("סגורות", self._theme.text, self._theme)
        layout.addWidget(self.closed_header)
        layout.addWidget(divider(self._theme))
        layout.addSpacing(16)

        self.done_zone = ClosedZone("בוצע", "done", "done", self._theme)
        self.cancel_zone = ClosedZone("בוטל", "cancel", "cancelled", self._theme)
        for zone in (self.done_zone, self.cancel_zone):
            zone.dropped.connect(self._on_drop)
            layout.addWidget(zone)
            layout.addSpacing(14)

        note = muted_label(
            "משימות סגורות אינן מוצגות בבורד — הן נשמרות בהיסטוריה, ושם ניתן לפתוח אותן מחדש.",
            self._theme,
            size=12,
            opacity=0.4,
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
        return holder

    def _on_drop(self, task_id: int, status: str) -> None:
        self._store.move(task_id, status)

    def _submit(self) -> None:
        created = self._store.add(
            self.description_input.text(),
            self.notes_input.text(),
            self.status_input.currentData(),
        )
        if created is None:
            return
        self.description_input.clear()
        self.notes_input.clear()
        self.status_input.setCurrentIndex(STATUS_ORDER.index("open"))

    def refresh(self) -> None:
        self.open_column.set_tasks(self._store.column(1))
        self.progress_column.set_tasks(self._store.column(2))
        self.closed_header.set_count(len(self._store.column(3)))
        self.done_zone.set_count(self._store.count_with_status("done"))
        self.cancel_zone.set_count(self._store.count_with_status("cancelled"))
