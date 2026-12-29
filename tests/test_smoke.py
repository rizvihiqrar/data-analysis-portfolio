import duckdb


def test_duckdb_runs():
    assert duckdb.sql("select 1 + 1").fetchone()[0] == 2
