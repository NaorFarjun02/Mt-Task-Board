"""Test fixtures: one QApplication, and a fresh database per test."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from app.__main__ import load_fonts
    from app.theme import serif

    application = QApplication.instance() or QApplication([])
    application.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    load_fonts()
    application.setFont(serif(15))
    yield application


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    target = tmp_path / "data"
    monkeypatch.setenv("TASKBOARD_DATA_DIR", str(target))
    return target


@pytest.fixture
def store(qapp, data_dir):
    from app.db import Database
    from app.store import Store

    database = Database(data_dir / "tasks.db")
    created = Store(database)
    yield created
    database.close()


@pytest.fixture
def window(qapp, store):
    from app.window import MainWindow

    main = MainWindow(store)
    main.resize(1440, 900)
    main.show()
    qapp.processEvents()
    yield main
    main.close()
