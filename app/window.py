"""The application window — header, tabs, and the three screens."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .store import Store
from .theme import THEMES, Theme, mono, serif, stylesheet
from .views.board import BoardView
from .views.common import kicker
from .views.history import HistoryView
from .views.lock import LockView
from .views.settings import SettingsView
from .views.task_dialog import TaskDialog

TABS = [("board", "בורד"), ("history", "היסטוריה"), ("settings", "הגדרות")]


class Paper(QWidget):
    """The window's ground, plus the two accent crosshairs in opposite corners."""

    def __init__(self, theme: Theme) -> None:
        super().__init__()
        self.theme = theme
        self.setAutoFillBackground(True)

    def set_theme(self, theme: Theme) -> None:
        self.theme = theme
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(self.theme.bg))

        crosshair = QColor(self.theme.accent)
        crosshair.setAlphaF(0.5)
        painter.setPen(QPen(crosshair, 1))
        for cx, cy in ((14 + 8, 14 + 8), (self.width() - 14 - 8, self.height() - 14 - 8)):
            painter.drawLine(cx, cy - 8, cx, cy + 8)
            painter.drawLine(cx - 8, cy, cx + 8, cy)
        painter.end()


class MainWindow(QMainWindow):
    def __init__(self, store: Store) -> None:
        super().__init__()
        self.store = store
        self.theme = THEMES.get(store.theme, THEMES["light"])
        self.current_tab = "board"

        self.setWindowTitle("ניהול משימות אישיות")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)

        self.paper = Paper(self.theme)
        self.setCentralWidget(self.paper)
        self._paper_layout = QVBoxLayout(self.paper)
        self._paper_layout.setContentsMargins(0, 0, 0, 0)

        self.screens = QStackedWidget()
        self._paper_layout.addWidget(self.screens)

        self._build_screens()
        self.store.changed.connect(self._refresh_status)
        self.apply_theme(self.theme.name, persist=False)

    # ── construction ──

    def _build_screens(self) -> None:
        self.lock_view = LockView(self.store, self.theme)
        self.lock_view.unlocked.connect(self.unlock)

        self.app_screen = QWidget()
        self.app_screen.setObjectName("Screen")
        app_layout = QVBoxLayout(self.app_screen)
        app_layout.setContentsMargins(40, 26, 40, 0)
        app_layout.setSpacing(0)
        app_layout.addWidget(self._build_header())
        app_layout.addSpacing(34)

        self.board_view = BoardView(self.store, self.theme)
        self.history_view = HistoryView(self.store, self.theme)
        self.settings_view = SettingsView(self.store, self.theme, self.save_file)
        self.board_view.task_opened.connect(self.open_task)
        self.history_view.task_opened.connect(self.open_task)
        self.settings_view.theme_changed.connect(self.apply_theme)

        self.views = QStackedWidget()
        for view in (self.board_view, self.history_view, self.settings_view):
            self.views.addWidget(view)

        scroller = QScrollArea()
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QScrollArea.Shape.NoFrame)
        scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroller.setWidget(self.views)
        app_layout.addWidget(scroller, 1)

        self.screens.addWidget(self.lock_view)
        self.screens.addWidget(self.app_screen)

    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("Screen")
        row = QHBoxLayout(header)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(20)

        identity = QVBoxLayout()
        identity.setContentsMargins(0, 0, 0, 0)
        identity.setSpacing(4)
        self.status_line = kicker("", self.theme, size=9.5, spacing=0.22)
        identity.addWidget(self.status_line)
        title = QLabel("ניהול משימות אישיות")
        title.setFont(serif(26, weight=QFont.Weight.Bold))
        title.setStyleSheet(f"color: {self.theme.text}; background: transparent;")
        identity.addWidget(title)
        row.addLayout(identity)
        row.addStretch(1)

        self.tab_buttons: dict[str, QPushButton] = {}
        for key, label in TABS:
            button = QPushButton(label)
            button.setProperty("variant", "tab")
            button.setFont(mono(11.5, spacing=0.12))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _=False, name=key: self.show_tab(name))
            self.tab_buttons[key] = button
            row.addWidget(button)

        lock_button = QPushButton("LOCK")
        lock_button.setProperty("variant", "lock")
        lock_button.setFont(mono(11, spacing=0.12))
        lock_button.setCursor(Qt.CursorShape.PointingHandCursor)
        lock_button.clicked.connect(self.lock)
        row.addSpacing(12)
        row.addWidget(lock_button)
        return header

    # ── state ──

    def show_tab(self, name: str) -> None:
        self.current_tab = name
        self.views.setCurrentIndex([key for key, _ in TABS].index(name))
        for key, button in self.tab_buttons.items():
            button.setProperty("active", "true" if key == name else "false")
            button.style().unpolish(button)
            button.style().polish(button)

    def unlock(self) -> None:
        self.screens.setCurrentWidget(self.app_screen)
        self.show_tab("board")
        self._refresh_status()

    def lock(self) -> None:
        self.lock_view.refresh()
        self.lock_view.reset()
        self.screens.setCurrentWidget(self.lock_view)

    @property
    def is_unlocked(self) -> bool:
        return self.screens.currentWidget() is self.app_screen

    def _refresh_status(self) -> None:
        self.status_line.setText(
            f"SQLITE·LIVE / {len(self.store.tasks)} TASKS / {self.theme.name.upper()}"
        )

    # ── theme ──

    def apply_theme(self, name: str, *, persist: bool = True) -> None:
        was_unlocked = self.is_unlocked
        tab = self.current_tab
        self.theme = THEMES.get(name, THEMES["light"])
        if persist:
            self.store.set_theme(self.theme.name)

        self.setStyleSheet(stylesheet(self.theme))
        self.paper.set_theme(self.theme)

        # Colours are baked into the widgets when they are built, so the screens
        # are rebuilt rather than repainted piecemeal.
        while self.screens.count():
            widget = self.screens.widget(0)
            self.screens.removeWidget(widget)
            widget.deleteLater()
        self._build_screens()

        self.settings_view.set_active_theme(self.theme.name)
        self.show_tab(tab)
        self.screens.setCurrentWidget(self.app_screen if was_unlocked else self.lock_view)
        self._refresh_status()

    # ── task editing ──

    def open_task(self, task_id: int) -> None:
        task = self.store.find(task_id)
        if task is None:
            return
        dialog = TaskDialog(task, self.theme, self)
        dialog.setStyleSheet(stylesheet(self.theme))
        if dialog.exec() != TaskDialog.DialogCode.Accepted:
            return
        if dialog.deleted:
            self.store.delete(task_id)
            return
        description, notes, status = dialog.values
        self.store.update(task_id, description, notes, status)

    # ── files ──

    def save_file(self, suggested_name: str, contents: str, file_filter: str) -> str | None:
        path, _ = QFileDialog.getSaveFileName(self, "שמירת קובץ", suggested_name, file_filter)
        if not path:
            return None
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(contents)
        return path
