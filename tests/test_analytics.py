import os
import tempfile
from datetime import datetime

import pandas as pd

from analytics import init_db, log_query, load_queries_as_df, stats_summary, top_commands, search_queries, export_queries_csv


def test_logging_and_stats():
    """Log queries and verify stats aggregation and top commands."""
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "test.db")
        init_db(db)

        log_query("u1", "hello", False, db_path=db)
        log_query("u1", "/add task 1", True, command="add", args="task 1", db_path=db)
        log_query("u2", "/list", True, command="list", db_path=db)

        df = load_queries_as_df(db)
        assert len(df) == 3

        total, commands_cnt, unique_users = stats_summary(db)
        assert total == 3
        assert commands_cnt == 2
        assert unique_users == 2

        top = top_commands(limit=2, db_path=db)
        assert set(top.columns) == {"command", "count"}
        assert top.iloc[0]["command"] in {"add", "list"}


def test_search_and_export():
    """Search across messages and export all queries to CSV."""
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "test.db")
        init_db(db)
        log_query("u1", "do homework", False, db_path=db)
        log_query("u1", "/add buy milk", True, command="add", args="buy milk", db_path=db)
        log_query("u1", "buy bread", False, db_path=db)

        res = search_queries("buy", db_path=db)
        assert not res.empty
        assert res["message"].str.contains("buy", case=False).any()

        out = os.path.join(tmp, "out.csv")
        path = export_queries_csv(out, db_path=db)
        assert os.path.exists(path)
        df = pd.read_csv(path)
        assert len(df) == 3


