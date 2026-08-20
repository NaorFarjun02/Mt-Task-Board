"""History: the closed tasks only, searchable, with the artboard's tri-state
column sorts. Ordering is done by the store, so the rules match the board."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import Task, format_date
from ..store import Store
from ..theme import Theme, mono, serif
from .board import field
from .common import effect_opacity, muted_label, status_tag

# column index → (heading, sort key or None, fixed width or None)
COLUMNS = [
    ("#", None, 56),
    ("תיאור", None, None),
    ("סטטוס", "status", 120),
    ("הערות", None, None),
    ("תאריך פתיחה", "created", 140),
    ("תאריך סגירה", "closed", 140),
    ("", None, 80),
]


class HistoryView(QWidget):
    task_opened = Signal(int)

    def __init__(self, store: Store, theme: Theme) -> None:
        super().__init__()
        self.setObjectName("History")
        self._store = store
        self._theme = theme
        self._sort_key = "closed"
        self._ascending = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_search_row())
        root.addSpacing(24)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setSortingEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self._on_header_clicked)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        for index, (_, _, width) in enumerate(COLUMNS):
            if width is None:
                header.setSectionResizeMode(index, QHeaderView.ResizeMode.Stretch)
            else:
                header.setSectionResizeMode(index, QHeaderView.ResizeMode.Fixed)
                self.table.setColumnWidth(index, width)
        root.addWidget(self.table)

        self.empty = muted_label("לא נמצאו רשומות מתאימות.", theme, size=13, opacity=0.4)
        self.empty.setContentsMargins(0, 24, 0, 24)
        root.addWidget(self.empty)
        root.addStretch(1)

        store.changed.connect(self.refresh)
        self.refresh()

    def _build_search_row(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(18)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("חיפוש בתיאור, הערות, סטטוס או תאריך")
        self.search_input.setMinimumHeight(40)
        self.search_input.textChanged.connect(lambda _: self.refresh())

        search_field = field("SEARCH", self.search_input, self._theme)
        label = search_field.layout().itemAt(0).widget()
        label.setFont(mono(10, spacing=0.16))
        search_field.setMaximumWidth(480)
        search_field.setMinimumWidth(260)
        row.addWidget(search_field, 1)

        note = muted_label("היסטוריה מציגה משימות סגורות בלבד — בוצע ובוטל.", self._theme, size=12.5, opacity=0.5)
        note.setWordWrap(True)
        note.setMaximumWidth(320)
        row.addWidget(note, 0, Qt.AlignmentFlag.AlignBottom)

        self.count_label = QLabel("0 רשומות")
        self.count_label.setFont(mono(11))
        self.count_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        self.count_label.setStyleSheet(f"color: {self._theme.text}; background: transparent;")
        effect_opacity(self.count_label, 0.45)
        row.addWidget(self.count_label, 0, Qt.AlignmentFlag.AlignBottom)
        row.addStretch(1)
        return holder

    # ── sorting ──

    def _arrow(self, key: str | None) -> str:
        if key is None:
            return ""
        if self._sort_key != key:
            return " ↕"
        return " ↑" if self._ascending else " ↓"

    def _on_header_clicked(self, index: int) -> None:
        key = COLUMNS[index][1]
        if key is None:
            return
        if self._sort_key == key:
            self._ascending = not self._ascending
        else:
            self._sort_key = key
            self._ascending = True
        self.refresh()

    # ── rendering ──

    def _text_item(self, text: str, font: QFont, opacity: float = 1.0) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFont(font)
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        if opacity < 1.0:
            colour = self.palette().text().color()
            colour.setAlphaF(opacity)
            item.setForeground(colour)
        return item

    def _add_row(self, index: int, task: Task) -> None:
        self.table.setItem(index, 0, self._text_item(str(task.id), mono(11), 0.5))
        self.table.setItem(index, 1, self._text_item(task.description, serif(14.5)))

        tag_holder = QWidget()
        tag_layout = QHBoxLayout(tag_holder)
        tag_layout.setContentsMargins(10, 4, 10, 4)
        tag_layout.addWidget(status_tag(task.status, self._theme))
        tag_layout.addStretch(1)
        self.table.setCellWidget(index, 2, tag_holder)

        self.table.setItem(index, 3, self._text_item(task.notes or "—", serif(13), 0.7))
        self.table.setItem(index, 4, self._text_item(format_date(task.created_at), mono(11.5)))
        self.table.setItem(index, 5, self._text_item(format_date(task.closed_at), mono(11.5)))

        button_holder = QWidget()
        button_layout = QHBoxLayout(button_holder)
        button_layout.setContentsMargins(6, 2, 6, 2)
        open_button = QPushButton("פתיחה")
        open_button.setProperty("variant", "ghost")
        open_button.setProperty("compact", "true")
        open_button.setFont(serif(12, weight=QFont.Weight.Bold))
        open_button.clicked.connect(lambda _=False, task_id=task.id: self.task_opened.emit(task_id))
        button_layout.addWidget(open_button)
        button_layout.addStretch(1)
        self.table.setCellWidget(index, 6, button_holder)

    def refresh(self) -> None:
        rows = self._store.history(self.search_input.text(), self._sort_key, self._ascending)

        self.table.setHorizontalHeaderLabels([f"{title}{self._arrow(key)}" for title, key, _ in COLUMNS])
        self.table.setRowCount(0)
        self.table.setRowCount(len(rows))
        for index, task in enumerate(rows):
            self._add_row(index, task)
            self.table.setRowHeight(index, 44)

        self.count_label.setText(f"{len(rows)} רשומות")
        self.empty.setVisible(not rows)
        self.table.setVisible(bool(rows))
