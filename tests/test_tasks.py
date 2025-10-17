import os
import tempfile

from analytics import init_db, add_task_sql, list_tasks_sql, delete_task_sql, clear_tasks_sql, count_tasks_sql, rename_task_sql, find_tasks_sql


def test_sqlite_task_crud_and_search():
    """End-to-end CRUD and search tests for SQLite-backed tasks."""
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "tasks.db")
        init_db(db)

        # add
        add_task_sql("u1", "task A", db)
        add_task_sql("u1", "task B", db)
        add_task_sql("u1", "buy milk", db)
        assert count_tasks_sql("u1", db) == 3

        # list
        items = list_tasks_sql("u1", db)
        assert [t for _, t in items] == ["task A", "task B", "buy milk"]

        # rename second
        assert rename_task_sql("u1", 2, "task B updated", db) is True
        items = list_tasks_sql("u1", db)
        assert [t for _, t in items] == ["task A", "task B updated", "buy milk"]

        # find
        found = find_tasks_sql("u1", "buy", db)
        assert len(found) == 1 and found[0][1] == "buy milk"

        # delete first
        removed = delete_task_sql("u1", 1, db)
        assert removed == "task A"
        assert count_tasks_sql("u1", db) == 2

        # clear
        cleared = clear_tasks_sql("u1", db)
        assert cleared == 2
        assert count_tasks_sql("u1", db) == 0


