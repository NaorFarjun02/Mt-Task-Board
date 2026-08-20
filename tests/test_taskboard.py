"""End-to-end behaviour, driven through the real widgets.

Assertions read tasks.db directly wherever persistence is the point, so the
tests prove the file changed rather than trusting the in-memory copy.
"""
from __future__ import annotations

import sqlite3

import pytest

from app.db import DEFAULT_CODE, SCHEMA, Database
from app.export import excel_xml, sql_dump
from app.models import STATUSES
from app.store import Store
from app.views.card import TaskCard
from app.views.task_dialog import TaskDialog


def rows_in(path):
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        return [dict(r) for r in connection.execute("SELECT * FROM tasks ORDER BY id")]


def setting_in(path, key):
    with sqlite3.connect(path) as connection:
        row = connection.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None


def find_card(column, text) -> TaskCard:
    for card in column.findChildren(TaskCard):
        if text in card.task.description:
            return card
    raise AssertionError(f"no card matching {text!r}")


# ── database and seeding ──

def test_first_run_seeds_database_and_code(store, data_dir):
    assert store.code == DEFAULT_CODE
    assert store.code_is_default
    assert len(rows_in(data_dir / "tasks.db")) == 7


def test_columns_ordered_by_rank_then_date(store):
    assert [t.description for t in store.column(1)] == [
        "לחדש את הביטוח של הרכב",
        "לקבוע תור לרופא שיניים",
        "לסדר את המסמכים בתיקייה הירוקה",
    ]
    assert len(store.column(2)) == 2 and len(store.column(3)) == 2


# ── lock screen ──

def test_wrong_code_keeps_the_app_locked(window):
    window.lock_view.code_input.setText("1111")
    window.lock_view.attempt()
    assert not window.is_unlocked
    assert "קוד שגוי" in window.lock_view.error.text()


def test_correct_code_unlocks_and_lock_returns(window):
    window.lock_view.code_input.setText(DEFAULT_CODE)
    window.lock_view.attempt()
    assert window.is_unlocked
    window.lock()
    assert not window.is_unlocked
    assert window.lock_view.code_input.text() == ""


def test_initial_code_is_revealed_only_until_it_changes(window, store):
    assert DEFAULT_CODE in window.lock_view.note.text()
    store.change_code(DEFAULT_CODE, "97531")
    window.lock_view.refresh()
    assert DEFAULT_CODE not in window.lock_view.note.text()


# ── the board ──

@pytest.fixture
def board(window):
    window.lock_view.code_input.setText(DEFAULT_CODE)
    window.lock_view.attempt()
    return window.board_view


def test_add_task_writes_through_to_sqlite(board, store, data_dir):
    board.description_input.setText("לבדוק את הייצוא")
    board.notes_input.setText("הערה לבדיקה")
    board.status_input.setCurrentIndex(0)  # urgent
    board._submit()

    saved = [r for r in rows_in(data_dir / "tasks.db") if r["description"] == "לבדוק את הייצוא"]
    assert len(saved) == 1
    assert saved[0]["status"] == "urgent" and saved[0]["notes"] == "הערה לבדיקה"
    assert saved[0]["closed_at"] is None
    assert board.description_input.text() == "" and board.status_input.currentData() == "open"


def test_blank_description_is_rejected(board, store):
    before = len(store.tasks)
    board.description_input.setText("   ")
    board._submit()
    assert len(store.tasks) == before


def test_new_card_appears_in_its_column(board, store):
    board.description_input.setText("משימה חדשה")
    board._submit()
    assert find_card(board.open_column, "משימה חדשה") is not None


@pytest.mark.parametrize(
    "status,expected_column",
    [("open", 1), ("in_progress", 2), ("done", 3), ("cancelled", 3)],
)
def test_drop_moves_task_to_every_destination(board, store, data_dir, status, expected_column):
    task = store.column(1)[0]
    board._on_drop(task.id, status)

    row = next(r for r in rows_in(data_dir / "tasks.db") if r["id"] == task.id)
    assert row["status"] == status
    assert STATUSES[status].column == expected_column


def test_closing_stamps_closed_at_and_reopening_clears_it(board, store, data_dir):
    task = store.column(1)[0]
    board._on_drop(task.id, "done")
    assert next(r for r in rows_in(data_dir / "tasks.db") if r["id"] == task.id)["closed_at"]

    board._on_drop(task.id, "open")
    assert next(r for r in rows_in(data_dir / "tasks.db") if r["id"] == task.id)["closed_at"] is None


def test_closed_tasks_leave_the_board(board, store):
    task = store.column(1)[0]
    board._on_drop(task.id, "done")
    assert all(card.task.id != task.id for card in board.open_column.findChildren(TaskCard))


def test_counts_track_the_columns(board, store):
    assert board.open_column.header.count.text() == "3"
    board._on_drop(store.column(1)[0].id, "done")
    assert board.open_column.header.count.text() == "2"
    assert board.done_zone.count.text().startswith("2")


# ── the edit dialog ──

def test_dialog_saves_edits(window, store, data_dir):
    task = store.column(1)[0]
    dialog = TaskDialog(task, window.theme)
    dialog.description_input.setText("תיאור מעודכן")
    dialog.notes_input.setPlainText("הערה מעודכנת")
    dialog.status_input.setCurrentIndex(4)  # stuck
    description, notes, status = dialog.values
    store.update(task.id, description, notes, status)

    row = next(r for r in rows_in(data_dir / "tasks.db") if r["id"] == task.id)
    assert row["description"] == "תיאור מעודכן"
    assert row["notes"] == "הערה מעודכנת"
    assert row["status"] == "stuck"


def test_dialog_delete_flag_removes_the_task(window, store, data_dir):
    task = store.column(1)[0]
    dialog = TaskDialog(task, window.theme)
    dialog._on_delete()
    assert dialog.deleted
    store.delete(task.id)
    assert all(r["id"] != task.id for r in rows_in(data_dir / "tasks.db"))


def test_dialog_is_prefilled_from_the_task(window, store):
    task = store.column(1)[0]
    dialog = TaskDialog(task, window.theme)
    assert dialog.description_input.text() == task.description
    assert dialog.status_input.currentData() == task.status


# ── history ──

@pytest.fixture
def history(window):
    window.lock_view.code_input.setText(DEFAULT_CODE)
    window.lock_view.attempt()
    window.show_tab("history")
    return window.history_view


def test_history_lists_closed_tasks_only(history):
    assert history.table.rowCount() == 2


def test_history_search_matches_description_notes_and_status(history):
    for needle, expected in (("ארנונה", 1), ("המכללה", 1), ("בוטל", 1), ("zzzz", 0)):
        history.search_input.setText(needle)
        assert history.table.rowCount() == expected, needle
    history.search_input.setText("")
    assert history.table.rowCount() == 2


def test_sorts_cycle_and_reverse(history, store):
    assert history._arrow("created") == " ↕"
    history._on_header_clicked(4)  # created
    assert history._ascending and history._arrow("created") == " ↑"
    ascending = [t.id for t in store.history("", "created", True)]
    history._on_header_clicked(4)
    assert not history._ascending
    assert [t.id for t in store.history("", "created", False)] == list(reversed(ascending))


def test_switching_sort_column_restarts_ascending(history):
    history._on_header_clicked(4)
    history._on_header_clicked(4)
    history._on_header_clicked(2)  # status
    assert history._sort_key == "status" and history._ascending


def test_status_sort_ranks_done_before_cancelled(history, store):
    ordered = store.history("", "status", True)
    assert [t.status for t in ordered] == ["done", "cancelled"]


# ── settings ──

@pytest.fixture
def settings(window):
    window.lock_view.code_input.setText(DEFAULT_CODE)
    window.lock_view.attempt()
    window.show_tab("settings")
    return window.settings_view


def test_export_scope_counts(settings):
    assert settings.export_button.text() == "ייצוא 5 משימות"
    settings.scope_closed.setChecked(True)
    assert settings.export_button.text() == "ייצוא 2 משימות"


def test_export_writes_rtl_spreadsheet(settings, store, tmp_path):
    written = {}
    settings._save_file = lambda name, contents, filt: written.update(name=name, body=contents)
    settings._export()

    assert written["name"] == "tasks-open.xls"
    assert "<DisplayRightToLeft/>" in written["body"]
    assert "לקבוע תור לרופא שיניים" in written["body"]
    assert "לשלם ארנונה" not in written["body"]


def test_sql_backup_restores_into_a_fresh_database(settings, store, tmp_path):
    written = {}
    settings._save_file = lambda name, contents, filt: written.update(name=name, body=contents)
    settings._dump_sql()
    assert written["name"] == "tasks-backup.sql"

    restored = tmp_path / "restored.db"
    connection = sqlite3.connect(restored)
    connection.executescript(SCHEMA)
    connection.executescript(written["body"])
    assert connection.execute("SELECT count(*) FROM tasks").fetchone()[0] == len(store.tasks)
    assert connection.execute(
        "SELECT value FROM settings WHERE key='access_code'"
    ).fetchone()[0] == store.code
    connection.close()


def test_code_change_guards(settings, store, data_dir):
    settings.current_code.setText("9999")
    settings._change_code()
    assert "שגוי" in settings.code_message.text()

    settings.current_code.setText(DEFAULT_CODE)
    settings.next_code.setText("12")
    settings._change_code()
    assert "4 תווים" in settings.code_message.text()

    settings.current_code.setText(DEFAULT_CODE)
    settings.next_code.setText("13579")
    settings._change_code()
    assert "עודכן" in settings.code_message.text()
    assert setting_in(data_dir / "tasks.db", "access_code") == "13579"
    assert settings.current_code.text() == "" and settings.next_code.text() == ""


def test_theme_switch_repaints_and_persists(window, store, data_dir):
    window.lock_view.code_input.setText(DEFAULT_CODE)
    window.lock_view.attempt()
    window.apply_theme("dark")
    assert window.theme.name == "dark"
    assert window.theme.bg == "#141618"
    assert setting_in(data_dir / "tasks.db", "theme") == "dark"
    assert window.status_line.text().endswith("DARK")
    assert window.is_unlocked  # rebuilding the screens must not log the user out


# ── persistence across restarts ──

def test_state_survives_a_restart(store, data_dir):
    store.add("משימה שנשמרת", "", "open")
    store.change_code(DEFAULT_CODE, "24680")
    path = data_dir / "tasks.db"

    reopened = Store(Database(path))
    assert any(t.description == "משימה שנשמרת" for t in reopened.tasks)
    assert reopened.code == "24680"
    assert not reopened.code_is_default


def test_backups_accumulate_and_prune_at_ten(data_dir):
    path = data_dir / "tasks.db"
    Database(path).close()
    for _ in range(13):
        Database(path).close()
    backups = sorted((path.parent / "backups").glob("tasks-*.db"))
    assert len(backups) == 10


# ── export formats in isolation ──

def test_excel_escapes_and_sizes_columns(store):
    body = excel_xml(store.tasks)
    assert body.count("<Column ss:AutoFitWidth=\"0\"") == 6
    assert "sHead" in body and "sAlt" in body


def test_sql_dump_doubles_quotes(store):
    store.add("it's a 'test'", "", "open")
    assert "'it''s a ''test'''" in sql_dump(store.tasks, store.code)
