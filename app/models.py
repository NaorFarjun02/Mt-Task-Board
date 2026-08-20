"""Task model and the status vocabulary the board is built around.

The seven statuses, their Hebrew labels and their column/rank ordering come
straight from the Broadsheet artboard: rank orders cards inside a column, and
ties break on creation date, oldest first.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone


@dataclass(frozen=True)
class Status:
    key: str
    label: str
    column: int
    rank: int


STATUSES: dict[str, Status] = {
    "urgent": Status("urgent", "דחוף", 1, 1),
    "important": Status("important", "חשוב", 1, 2),
    "open": Status("open", "פתוח", 1, 3),
    "in_progress": Status("in_progress", "בתהליך", 2, 1),
    "stuck": Status("stuck", "תקוע", 2, 2),
    "done": Status("done", "בוצע", 3, 1),
    "cancelled": Status("cancelled", "בוטל", 3, 2),
}

# Reaching either of these closes a task and stamps closed_at.
CLOSING = ("done", "cancelled")

COLUMN_OPEN, COLUMN_PROGRESS, COLUMN_CLOSED = 1, 2, 3


def label_of(status: str) -> str:
    known = STATUSES.get(status)
    return known.label if known else status


def rank_of(status: str) -> int:
    known = STATUSES.get(status)
    return known.rank if known else 99


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_date(iso: str | None) -> str:
    """dd.mm.yyyy, or an em dash when there is no date — as the artboard shows it."""
    if not iso:
        return "—"
    try:
        moment = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return "—"
    return moment.astimezone().strftime("%d.%m.%Y")


@dataclass
class Task:
    id: int
    description: str
    notes: str
    status: str
    created_at: str
    closed_at: str | None = None

    @property
    def is_closed(self) -> bool:
        return self.status in CLOSING

    @property
    def column(self) -> int:
        known = STATUSES.get(self.status)
        return known.column if known else COLUMN_OPEN

    def with_status(self, status: str) -> "Task":
        """Move to a status, stamping closed_at on the way out and clearing it on return."""
        closing = status in CLOSING
        return replace(
            self,
            status=status,
            closed_at=(self.closed_at or now_iso()) if closing else None,
        )

    def sort_key(self) -> tuple[int, str]:
        return (rank_of(self.status), self.created_at)

    def haystack(self) -> str:
        """Everything the history search looks through."""
        return " ".join(
            [
                self.description,
                self.notes or "",
                label_of(self.status),
                format_date(self.created_at),
                format_date(self.closed_at),
            ]
        ).lower()
