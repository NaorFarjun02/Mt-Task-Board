"""In-memory state over the database, with a single `changed` signal the views
listen to. Every mutation writes through to SQLite immediately."""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from .db import Database
from .models import CLOSING, Task, now_iso, rank_of

CODE_WRONG = "הקוד הנוכחי שגוי."
CODE_TOO_SHORT = "הקוד החדש חייב להיות באורך 4 תווים ומעלה."
CODE_SAVED = "הקוד עודכן ונשמר."
MIN_CODE_LENGTH = 4


class Store(QObject):
    changed = Signal()

    def __init__(self, db: Database) -> None:
        super().__init__()
        self._db = db
        self._tasks = db.tasks()
        self._code = db.get_setting("access_code", "")
        self.code_is_default = db.first_run

    # ── reads ──

    @property
    def tasks(self) -> list[Task]:
        return list(self._tasks)

    @property
    def code(self) -> str:
        return self._code

    @property
    def db_path(self):
        return self._db.path

    @property
    def theme(self) -> str:
        return self._db.get_setting("theme", "light") or "light"

    def set_theme(self, name: str) -> None:
        self._db.set_setting("theme", name)

    def column(self, number: int) -> list[Task]:
        """Cards in one board column: by rank, then oldest first."""
        return sorted((t for t in self._tasks if t.column == number), key=Task.sort_key)

    def count_with_status(self, status: str) -> int:
        return sum(1 for t in self._tasks if t.status == status)

    def find(self, task_id: int) -> Task | None:
        return next((t for t in self._tasks if t.id == task_id), None)

    def history(self, search: str = "", sort_key: str = "closed", ascending: bool = False) -> list[Task]:
        closed = [t for t in self._tasks if t.status in CLOSING]

        if sort_key == "status":
            key = lambda t: rank_of(t.status)
        elif sort_key == "created":
            key = lambda t: t.created_at
        else:
            key = lambda t: t.closed_at or ""
        closed.sort(key=key, reverse=not ascending)

        needle = search.strip().lower()
        if needle:
            closed = [t for t in closed if needle in t.haystack()]
        return closed

    def scope_rows(self, scope: str) -> list[Task]:
        want_closed = scope == "closed"
        return [t for t in self._tasks if t.is_closed == want_closed]

    # ── writes ──

    def _commit(self) -> None:
        self._db.replace_tasks(self._tasks)
        self.changed.emit()

    def add(self, description: str, notes: str, status: str) -> Task | None:
        description = description.strip()
        if not description:
            return None
        task = Task(
            id=max((t.id for t in self._tasks), default=0) + 1,
            description=description,
            notes=notes.strip(),
            status=status,
            created_at=now_iso(),
            closed_at=now_iso() if status in CLOSING else None,
        )
        self._tasks.append(task)
        self._commit()
        return task

    def move(self, task_id: int, status: str) -> None:
        task = self.find(task_id)
        if task is None or task.status == status:
            return
        self._tasks = [t.with_status(status) if t.id == task_id else t for t in self._tasks]
        self._commit()

    def update(self, task_id: int, description: str, notes: str, status: str) -> None:
        updated = []
        for task in self._tasks:
            if task.id != task_id:
                updated.append(task)
                continue
            moved = task.with_status(status)
            moved.description = description.strip() or task.description
            moved.notes = notes.strip()
            updated.append(moved)
        self._tasks = updated
        self._commit()

    def delete(self, task_id: int) -> None:
        self._tasks = [t for t in self._tasks if t.id != task_id]
        self._commit()

    def change_code(self, current: str, new: str) -> tuple[bool, str]:
        if current != self._code:
            return False, CODE_WRONG
        if len(new.strip()) < MIN_CODE_LENGTH:
            return False, CODE_TOO_SHORT
        self._code = new.strip()
        self._db.set_setting("access_code", self._code)
        self.code_is_default = False
        self.changed.emit()
        return True, CODE_SAVED
