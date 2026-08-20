"""Entry point: fonts, right-to-left layout, database, window."""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from .db import Database
from .paths import APP_NAME, ORGANISATION, asset, database_path
from .theme import serif
from .store import Store
from .window import MainWindow

FONT_FILES = ("FrankRuhlLibre-Regular.ttf", "FrankRuhlLibre-Bold.ttf")


def load_fonts() -> None:
    """Qt does not instantiate the variable original, so pinned static cuts ship
    with the app (see tools/make_static_fonts.py)."""
    for name in FONT_FILES:
        path = asset(name)
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORGANISATION)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    load_fonts()
    # Set as the application default rather than in the stylesheet: a QSS
    # font-size would override every per-widget setFont() in the views.
    app.setFont(serif(15))

    icon = asset("icon.ico")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))

    database = Database(database_path())
    store = Store(database)

    window = MainWindow(store)
    window.show()
    try:
        return app.exec()
    finally:
        database.close()


if __name__ == "__main__":
    sys.exit(main())
