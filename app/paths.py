"""Where the app keeps its data.

Qt resolves the per-user application data folder for each platform:
%APPDATA%/MtTaskBoard on Windows, ~/.local/share/MtTaskBoard on Linux,
~/Library/Application Support/MtTaskBoard on macOS. TASKBOARD_DATA_DIR
overrides it, which is what the tests use.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "MtTaskBoard"
ORGANISATION = "MtTaskBoard"


def data_dir() -> Path:
    override = os.environ.get("TASKBOARD_DATA_DIR")
    if override:
        return Path(override)

    from PySide6.QtCore import QStandardPaths

    location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    if not location:  # no writable location reported — sit beside the executable
        location = str(Path(sys.argv[0]).resolve().parent / APP_NAME)
    return Path(location)


def database_path() -> Path:
    return data_dir() / "tasks.db"


def asset(name: str) -> Path:
    """Assets live next to the package in development and inside the PyInstaller
    bundle once frozen."""
    bundled = getattr(sys, "_MEIPASS", None)
    root = Path(bundled) if bundled else Path(__file__).resolve().parent.parent
    return root / "assets" / name
