import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Optional, Tuple

import pandas as pd


DEFAULT_DB_PATH = "queries.db"


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Initialize SQLite database and ensure required tables exist."""
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS queries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    message TEXT NOT NULL,
                    is_command INTEGER NOT NULL,
                    command TEXT,
                    args TEXT,
                    ts TEXT NOT NULL
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    text TEXT NOT NULL
                )
                """
            )
            conn.commit()


def log_query(
    user_id: str,
    message: str,
    is_command: bool,
    command: Optional[str] = None,
    args: Optional[str] = None,
    ts: Optional[datetime] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Insert a user query/command into the queries table with timestamp."""
    if ts is None:
        ts = datetime.utcnow()

    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                INSERT INTO queries (user_id, message, is_command, command, args, ts)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(user_id),
                    message,
                    1 if is_command else 0,
                    command,
                    args,
                    ts.isoformat(),
                ),
            )
            conn.commit()


def load_queries_as_df(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Load all queries into a Pandas DataFrame (ts parsed as datetime)."""
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query("SELECT * FROM queries", conn, parse_dates=["ts"])


def stats_summary(db_path: str = DEFAULT_DB_PATH) -> Tuple[int, int, int]:
    """Return (total_queries, command_count, unique_users)."""
    df = load_queries_as_df(db_path)
    if df.empty:
        return 0, 0, 0

    total = len(df)
    commands = int((df["is_command"] == 1).sum())
    unique_users = df["user_id"].nunique()
    return total, commands, unique_users


def top_commands(limit: int = 5, db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return a DataFrame with most used commands and their counts."""
    df = load_queries_as_df(db_path)
    if df.empty:
        return pd.DataFrame(columns=["command", "count"])

    df_cmds = df[df["is_command"] == 1]
    if df_cmds.empty:
        return pd.DataFrame(columns=["command", "count"])

    return (
        df_cmds["command"].fillna("")
        .value_counts()
        .head(limit)
        .rename_axis("command")
        .reset_index(name="count")
    )


def export_queries_csv(output_path: str, db_path: str = DEFAULT_DB_PATH) -> str:
    """Export all queries to a CSV file and return the file path."""
    df = load_queries_as_df(db_path)
    df.to_csv(output_path, index=False)
    return output_path


def search_queries(term: str, limit: int = 10, db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Full-text search (case-insensitive) across message column, limited size."""
    df = load_queries_as_df(db_path)
    if df.empty:
        return df
    mask = df["message"].str.contains(term, case=False, na=False)
    return df.loc[mask].sort_values("ts", ascending=False).head(limit)


# --- Tasks CRUD using SQLite ---
def add_task_sql(user_id: str, text: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Create a new task for user and return created task id."""
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute(
                "INSERT INTO tasks (user_id, text) VALUES (?, ?)",
                (str(user_id), text),
            )
            conn.commit()
            return int(cur.lastrowid)


def list_tasks_sql(user_id: str, db_path: str = DEFAULT_DB_PATH) -> list:
    """List tasks as (id, text) tuples in ascending id order for user."""
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute("SELECT id, text FROM tasks WHERE user_id = ? ORDER BY id ASC", (str(user_id),))
            rows = cur.fetchall()
            return [(int(r[0]), r[1]) for r in rows]


def delete_task_sql(user_id: str, index_1_based: int, db_path: str = DEFAULT_DB_PATH) -> Optional[str]:
    """Delete task by the 1-based position in list; return removed text or None."""
    tasks = list_tasks_sql(user_id, db_path)
    idx = index_1_based - 1
    if idx < 0 or idx >= len(tasks):
        return None
    task_id, text = tasks[idx]
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, str(user_id)))
            conn.commit()
    return text


def clear_tasks_sql(user_id: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Remove all tasks for user and return number of rows deleted."""
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute("DELETE FROM tasks WHERE user_id = ?", (str(user_id),))
            conn.commit()
            return cur.rowcount


def count_tasks_sql(user_id: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Return count of tasks for user."""
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id = ?", (str(user_id),))
            return int(cur.fetchone()[0])


def rename_task_sql(user_id: str, index_1_based: int, new_text: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Rename task by list position; return True if updated, else False."""
    tasks = list_tasks_sql(user_id, db_path)
    idx = index_1_based - 1
    if idx < 0 or idx >= len(tasks):
        return False
    task_id, _ = tasks[idx]
    with sqlite3.connect(db_path) as conn:
        with closing(conn.cursor()) as cur:
            cur.execute("UPDATE tasks SET text = ? WHERE id = ? AND user_id = ?", (new_text, task_id, str(user_id)))
            conn.commit()
            return cur.rowcount > 0


def find_tasks_sql(user_id: str, term: str, db_path: str = DEFAULT_DB_PATH) -> list:
    """Find tasks containing term (case-insensitive); return list of (id, text)."""
    term_like = f"%{term}%"
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        with closing(conn.cursor()) as cur:
            cur.execute(
                "SELECT id, text FROM tasks WHERE user_id = ? AND LOWER(text) LIKE LOWER(?) ORDER BY id ASC",
                (str(user_id), term_like),
            )
            rows = cur.fetchall()
            return [(int(r["id"]), r["text"]) for r in rows]


