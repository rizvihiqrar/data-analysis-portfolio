"""Small helpers shared by the cards."""
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent


def connect():
    """A fresh in-memory DuckDB connection."""
    return duckdb.connect(":memory:")


def load(con, tables):
    """Register each pandas DataFrame in `tables` as a table of the same name."""
    for name, frame in tables.items():
        con.register(f"_{name}", frame)
        con.execute(f"create or replace table {name} as select * from _{name}")


def run_sql_file(con, path):
    """Run every statement in a .sql file (split on semicolons at line ends)."""
    text = Path(path).read_text(encoding="utf-8")
    for statement in text.split(";\n"):
        if statement.strip():
            con.execute(statement)


def sql_path(path):
    """A file path made safe to put inside a SQL string literal."""
    return Path(path).as_posix().replace("'", "''")


def money(value):
    """Round to cents the same way everywhere."""
    return round(float(value) + 1e-9, 2)


def read_queries(path):
    """Split a .sql file into {name: sql} using the '-- name:' markers."""
    parts = re.split(r"^-- name: (\w+)\n", Path(path).read_text(encoding="utf-8"), flags=re.M)
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}
