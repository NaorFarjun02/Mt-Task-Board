"""The access screen. Nothing else in the app is reachable until the code matches."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..db import DEFAULT_CODE
from ..store import Store
from ..theme import Theme, mono, serif
from .board import field
from .common import kicker, muted_label

WRONG_CODE = "קוד שגוי. נסה שוב."


class LockView(QWidget):
    unlocked = Signal()

    def __init__(self, store: Store, theme: Theme) -> None:
        super().__init__()
        self.setObjectName("Screen")
        self._store = store
        self._theme = theme

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 40, 40, 40)
        outer.addStretch(1)

        panel = QWidget()
        panel.setMaximumWidth(430)
        panel.setMinimumWidth(430)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(kicker("LOCAL·NODE / ACCESS·REQUIRED", theme, size=10, spacing=0.24))
        layout.addSpacing(16)

        # QLabel has no line-height property, so the masthead's 0.95 leading comes
        # from rich text — two lines set as tight as the design sets them.
        title = QLabel('<div style="line-height:95%">ניהול<br>משימות</div>')
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setFont(serif(56, weight=QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        title.setStyleSheet(f"color: {theme.text}; background: transparent;")
        layout.addWidget(title)
        layout.addSpacing(12)

        blurb = muted_label("מערכת אישית שרצה על המחשב שלך. הזן את הקוד הייעודי כדי להיכנס.", theme, size=15, opacity=0.55)
        blurb.setWordWrap(True)
        layout.addWidget(blurb)
        layout.addSpacing(30)

        self.code_input = QLineEdit()
        self.code_input.setObjectName("CodeInput")
        self.code_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.code_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.code_input.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.code_input.setMinimumHeight(50)
        self.code_input.setFont(mono(20, spacing=0.5))
        self.code_input.returnPressed.connect(self.attempt)

        code_field = field("ACCESS CODE", self.code_input, theme)
        code_field.layout().itemAt(0).widget().setFont(mono(10, spacing=0.16))
        layout.addWidget(code_field)
        layout.addSpacing(14)

        enter = QPushButton("כניסה למערכת")
        enter.setProperty("variant", "primary")
        enter.setMinimumHeight(46)
        enter.clicked.connect(self.attempt)
        layout.addWidget(enter)
        layout.addSpacing(14)

        self.error = QLabel("")
        self.error.setFont(serif(13))
        self.error.setStyleSheet(f"color: {theme.danger}; background: transparent;")
        layout.addWidget(self.error)
        layout.addSpacing(8)

        self.note = muted_label("", theme, size=10, opacity=0.45, monospace=True)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)

        outer.addWidget(panel, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch(1)
        self.refresh()

    def refresh(self) -> None:
        """The design's server-mode note hides the code; on a fresh database that
        would lock the owner out, so the seeded code is shown until it is changed."""
        note = "הנתונים נשמרים במסד SQLite מקומי. הקוד הייעודי נשמר בטבלת settings."
        if self._store.code_is_default:
            note += f"  קוד ראשוני: {DEFAULT_CODE}"
        self.note.setText(note)

    def reset(self) -> None:
        self.code_input.clear()
        self.error.clear()
        self.code_input.setFocus()

    def attempt(self) -> None:
        if self.code_input.text() == self._store.code:
            self.code_input.clear()
            self.error.clear()
            self.unlocked.emit()
        else:
            self.error.setText(WRONG_CODE)
