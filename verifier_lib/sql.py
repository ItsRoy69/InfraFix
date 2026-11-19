from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from pathlib import Path


def run_query(db_path: Path, query: str) -> list[tuple]:
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = None
        return connection.execute(query).fetchall()


def check_sql(db_path: Path, query: str, reference_query: str) -> list[str]:
    actual = run_query(db_path, query)
    expected = run_query(db_path, reference_query)
    if len(actual) != len(expected):
        return [f"row count mismatch: expected {len(expected)}, got {len(actual)}"]
    if set(actual) != set(expected):
        return ["result rows differ"]
    return []
