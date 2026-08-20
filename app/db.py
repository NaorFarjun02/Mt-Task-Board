"""SQLite persistence.

The schema uses the exact table and column names the artboard's own SQL backup
writes, so a dump taken from the app is a valid restore script for it.
"""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import Task

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    notes       TEXT,
    status      TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    closed_at   TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
"""

DEFAULT_CODE = "2468"
BACKUPS_KEPT = 10


def _seed_tasks() -> list[Task]:
    """The artboard's seven sample tasks, dated relative to first run."""
    def days_ago(n: int) -> str:
        return (datetime.now(timezone.utc) - timedelta(days=n)).isoformat()

    return [
        Task(1, "לחדש את הביטוח של הרכב", "להשוות שתי הצעות לפני חתימה", "urgent", days_ago(2)),
        Task(2, "לקבוע תור לרופא שיניים", "", "important", days_ago(5)),
        Task(3, "לסדר את המסמכים בתיקייה הירוקה", "אין דחיפות", "open", days_ago(9)),
        Task(4, "להכין מצגת לסיכום הרבעון", "שלד קיים, חסרים גרפים", "in_progress", days_ago(3)),
        Task(5, "להעביר דירה — הצעת מחיר מהמובילים", "מחכה לחזרה מהם", "stuck", days_ago(12)),
        Task(6, "לשלם ארנונה", "", "done", days_ago(20), days_ago(14)),
        Task(7, "להירשם לקורס צילום", "התבטל מצד המכללה", "cancelled", days_ago(30), days_ago(22)),
    ]


class Database:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existed = self.path.exists()
        if existed:
            self._backup()
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()
        self.first_run = not existed or self.get_setting("access_code") is None
        if self.first_run:
            self._seed()

    # ── lifecycle ──

    @property
    def backup_dir(self) -> Path:
        return self.path.parent / "backups"

    def _backup(self) -> Path | None:
        """Copy the database aside before opening it, while no WAL is in flight,
        then keep only the most recent BACKUPS_KEPT copies."""
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self.backup_dir / f"tasks-{stamp}.db"
        suffix = 1
        while target.exists():  # more than one launch inside the same second
            suffix += 1
            target = self.backup_dir / f"tasks-{stamp}-{suffix}.db"
        try:
            shutil.copy2(self.path, target)
        except OSError:
            return None
        for stale in sorted(self.backup_dir.glob("tasks-*.db"), reverse=True)[BACKUPS_KEPT:]:
            stale.unlink(missing_ok=True)
        return target

    def _seed(self) -> None:
        self.set_setting("access_code", DEFAULT_CODE)
        self.replace_tasks(_seed_tasks())

    def close(self) -> None:
        self._conn.close()

    # ── settings ──

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._conn.commit()

    # ── tasks ──

    def tasks(self) -> list[Task]:
        rows = self._conn.execute(
            "SELECT id, description, notes, status, created_at, closed_at FROM tasks ORDER BY id"
        ).fetchall()
        return [
            Task(
                id=row["id"],
                description=row["description"],
                notes=row["notes"] or "",
                status=row["status"],
                created_at=row["created_at"],
                closed_at=row["closed_at"],
            )
            for row in rows
        ]

    def replace_tasks(self, tasks: list[Task]) -> None:
        """Write the whole set in one transaction — the same shape as the
        artboard's own backup script, and atomic at this scale."""
        with self._conn:
            self._conn.execute("DELETE FROM tasks")
            self._conn.executemany(
                "INSERT INTO tasks (id, description, notes, status, created_at, closed_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (t.id, t.description, t.notes or None, t.status, t.created_at, t.closed_at)
                    for t in tasks
                ],
            )
