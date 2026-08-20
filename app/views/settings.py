"""Settings: theme, Excel export, access code and the database pane."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ..export import excel_xml, sql_dump
from ..store import Store
from ..theme import Theme, mono, serif
from .board import field
from .common import effect_opacity, kicker, leading_row, muted_label

# A callable taking (suggested filename, contents, dialog filter) and returning
# the path written, or None when the user cancelled. Injected so tests can run
# the export without a real file dialog.
FileSaver = Callable[[str, str, str], "str | None"]


def section(kicker_text: str, title: str, blurb: str, theme: Theme) -> tuple[QWidget, QVBoxLayout]:
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)

    layout.addWidget(kicker(kicker_text, theme, size=10, spacing=0.2))
    layout.addSpacing(10)

    heading = QLabel(title)
    heading.setFont(serif(22, weight=QFont.Weight.Bold))
    heading.setStyleSheet(f"color: {theme.text}; background: transparent;")
    layout.addWidget(heading)
    layout.addSpacing(6)

    if blurb:
        note = muted_label(blurb, theme, size=13.5, opacity=0.6)
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addSpacing(16)
    return holder, layout


class SettingsView(QWidget):
    theme_changed = Signal(str)

    def __init__(self, store: Store, theme: Theme, file_saver: FileSaver) -> None:
        super().__init__()
        self.setObjectName("Settings")
        self._store = store
        self._theme = theme
        self._save_file = file_saver

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        block = QWidget()
        block.setMaximumWidth(1100)
        grid = QGridLayout(block)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(52)
        grid.setVerticalSpacing(52)
        grid.addWidget(self._display_section(), 0, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self._export_section(), 0, 1, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self._security_section(), 0, 2, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self._database_section(), 1, 0, Qt.AlignmentFlag.AlignTop)
        for column in range(3):
            grid.setColumnStretch(column, 1)
        grid.setRowStretch(2, 1)

        outer.addWidget(block)
        outer.addStretch(1)

        store.changed.connect(self.refresh)
        self.refresh()

    # ── sections ──

    def _display_section(self) -> QWidget:
        holder, layout = section("DISPLAY", "רקע", "מעבר בין מצב בהיר למצב כהה. הבחירה נשמרת מקומית.", self._theme)

        segmented = QWidget()
        segmented.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        row = QHBoxLayout(segmented)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self.light_button = QPushButton("בהיר")
        self.dark_button = QPushButton("כהה")
        for button, name in ((self.light_button, "light"), (self.dark_button, "dark")):
            button.setProperty("variant", "seg")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, value=name: self.theme_changed.emit(value))
            row.addWidget(button)

        group = QButtonGroup(self)
        group.addButton(self.light_button)
        group.addButton(self.dark_button)
        group.setExclusive(True)

        layout.addLayout(leading_row(segmented))
        return holder

    def _export_section(self) -> QWidget:
        holder, layout = section(
            "EXPORT",
            "ייצוא לאקסל",
            "בחר אילו משימות לייצא. הקובץ נפתח באקסל כגיליון מימין לשמאל, "
            "עם טבלה מעוצבת ורוחב עמודות מותאם לתוכן.",
            self._theme,
        )

        self.scope_open = QRadioButton("משימות פתוחות (כולל בתהליך ותקוע)")
        self.scope_closed = QRadioButton("משימות סגורות (בוצע / בוטל)")
        self.scope_open.setChecked(True)
        for button in (self.scope_open, self.scope_closed):
            button.setFont(serif(14))
            button.setMinimumHeight(24)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.toggled.connect(lambda _=False: self.refresh())
            layout.addWidget(button)
            layout.addSpacing(12)

        self.export_button = QPushButton("ייצוא 0 משימות")
        self.export_button.setProperty("variant", "primary")
        self.export_button.clicked.connect(self._export)
        layout.addLayout(leading_row(self.export_button))
        return holder

    def _security_section(self) -> QWidget:
        holder, layout = section(
            "SECURITY", "קוד ייעודי", "הקוד נשמר במסד הנתונים בטבלת settings. לפחות 4 תווים.", self._theme
        )

        self.current_code = QLineEdit()
        self.current_code.setEchoMode(QLineEdit.EchoMode.Password)
        self.current_code.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.next_code = QLineEdit()
        self.next_code.setEchoMode(QLineEdit.EchoMode.Password)
        self.next_code.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.next_code.returnPressed.connect(self._change_code)

        for label, widget in (("קוד נוכחי", self.current_code), ("קוד חדש", self.next_code)):
            layout.addWidget(field(label, widget, self._theme))
            layout.addSpacing(12)

        update = QPushButton("עדכון קוד")
        update.setProperty("variant", "secondary")
        update.clicked.connect(self._change_code)
        layout.addLayout(leading_row(update))
        layout.addSpacing(12)

        self.code_message = QLabel("")
        self.code_message.setFont(serif(13))
        self.code_message.setWordWrap(True)
        self.code_message.setStyleSheet(f"color: {self._theme.accent}; background: transparent;")
        layout.addWidget(self.code_message)

        holder.setMaximumWidth(320)
        return holder

    def _database_section(self) -> QWidget:
        holder, layout = section("DATABASE", "מסד הנתונים", "", self._theme)

        self.database_note = muted_label("", self._theme, size=13.5, opacity=0.6)
        self.database_note.setWordWrap(True)
        layout.addWidget(self.database_note)
        layout.addSpacing(10)

        self.database_path = QLabel("")
        self.database_path.setFont(mono(11))
        self.database_path.setWordWrap(True)
        self.database_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.database_path.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.database_path.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.database_path.setStyleSheet(f"color: {self._theme.text}; background: transparent;")
        effect_opacity(self.database_path, 0.55)
        layout.addWidget(self.database_path)
        layout.addSpacing(14)

        backup = QPushButton("הורדת גיבוי SQL")
        backup.setProperty("variant", "secondary")
        backup.clicked.connect(self._dump_sql)
        layout.addLayout(leading_row(backup))
        return holder

    # ── actions ──

    @property
    def scope(self) -> str:
        return "closed" if self.scope_closed.isChecked() else "open"

    def _export(self) -> None:
        rows = self._store.scope_rows(self.scope)
        self._save_file(f"tasks-{self.scope}.xls", excel_xml(rows), "Excel (*.xls)")

    def _dump_sql(self) -> None:
        self._save_file("tasks-backup.sql", sql_dump(self._store.tasks, self._store.code), "SQL (*.sql)")

    def _change_code(self) -> None:
        ok, message = self._store.change_code(self.current_code.text(), self.next_code.text())
        self.code_message.setText(message)
        self.code_message.setStyleSheet(
            f"color: {self._theme.accent if ok else self._theme.danger}; background: transparent;"
        )
        if ok:
            self.current_code.clear()
            self.next_code.clear()

    def refresh(self) -> None:
        self.export_button.setText(f"ייצוא {len(self._store.scope_rows(self.scope))} משימות")
        self.database_note.setText(
            "הנתונים נשמרים במסד SQLite מקומי על המחשב הזה. הקוד הייעודי נשמר בטבלת settings."
        )
        self.database_path.setText(f"sqlite: {self._store.db_path}")

    def set_active_theme(self, name: str) -> None:
        self.light_button.setChecked(name == "light")
        self.dark_button.setChecked(name == "dark")
        for button in (self.light_button, self.dark_button):
            button.setProperty("active", "true" if button.isChecked() else "false")
            button.style().unpolish(button)
            button.style().polish(button)
