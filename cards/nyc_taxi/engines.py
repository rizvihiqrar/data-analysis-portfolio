"""Three ways to answer the same three questions, and one timer.

A: DuckDB reading the Parquet file directly.   B: DuckDB with the cleaned rows loaded into a table.
C: SQLite (a plain row-store database) with the same cleaned rows in an ordinary table and no index.
"""
import sqlite3
import statistics
import time

import duckdb

from common.db import sql_path

DATE_RANGE = ("2024-01-01", "2024-02-01")

# Each row gets one reason, checked in this order, so the counts add up to the row count.
REASON_SQL = """
case
  when tpep_pickup_datetime < timestamp '2024-01-01' or tpep_pickup_datetime >= timestamp '2024-02-01' then 'pickup outside January 2024'
  when tpep_dropoff_datetime < tpep_pickup_datetime then 'drop-off before pickup'
  when fare_amount is null or fare_amount <= 0 then 'fare not positive'
  when trip_distance is null or trip_distance <= 0 or trip_distance >= 200 then 'impossible distance'
  else 'kept'
end
"""

CLEAN_SELECT = """
select tpep_pickup_datetime as pickup, trip_distance as distance, PULocationID as pu,
       payment_type, fare_amount as fare, tip_amount as tip, total_amount as total
from {source} where {reason} = 'kept'
"""

QUESTIONS = {
    "Q1 Average total fare by pickup hour": """
        select {hour} as hour, count(*) as trips, round(avg(total), 2) as avg_total
        from {src} t group by 1 order by 1""",
    "Q2 Ten busiest pickup zones": """
        select z.zone, z.borough, count(*) as trips
        from {src} t join zones z on z.id = t.pu
        group by 1, 2 order by trips desc, z.zone limit 10""",
    "Q3 Card tip share by trip distance": """
        select case when distance < 1 then '1 under 1 mile' when distance < 3 then '2 1 to 3 miles'
                    when distance < 10 then '3 3 to 10 miles' else '4 10 miles or more' end as band,
               count(*) as trips, round(avg(tip / fare) * 100, 2) as avg_tip_pct
        from {src} t where payment_type = 1 group by 1 order by 1""",
}
HOUR = {"duckdb": "hour(pickup)", "sqlite": "cast(strftime('%H', pickup) as integer)"}


def sql_for(question, engine, src):
    return QUESTIONS[question].format(hour=HOUR[engine], src=src)


def quality(con, parquet):
    return con.execute(
        f"select {REASON_SQL} as reason, count(*) as rows from read_parquet('{sql_path(parquet)}') group by 1 "
        "order by case reason when 'kept' then 0 else 1 end, rows desc"
    ).fetchdf()


def load_zones(con, zones_csv):
    con.execute(
        f"create or replace table zones as select LocationID as id, Borough as borough, Zone as zone "
        f"from read_csv('{sql_path(zones_csv)}', header = true)"
    )


def parquet_source(parquet):
    return "read_parquet('" + sql_path(parquet) + "')"


def duckdb_engines(parquet, zones_csv):
    """Return (connection, source for A, source for B). B's table is built here, so call timed(...) on it after."""
    con = duckdb.connect(":memory:")
    load_zones(con, zones_csv)
    src_a = f"({CLEAN_SELECT.format(source=parquet_source(parquet), reason=REASON_SQL)})"
    t0 = time.perf_counter()
    con.execute(f"create or replace table clean_trips as {CLEAN_SELECT.format(source=parquet_source(parquet), reason=REASON_SQL)}")
    load_seconds = time.perf_counter() - t0
    return con, src_a, "clean_trips", load_seconds


def sqlite_engine(con, path, zones_csv):
    """Copy the cleaned rows (already filtered by DuckDB) and the zones into a SQLite file; return (db, seconds)."""
    if path.exists():
        path.unlink()
    db = sqlite3.connect(path)
    db.execute("create table clean_trips (pickup text, distance real, pu integer, payment_type integer, fare real, tip real, total real)")
    db.execute("create table zones (id integer, borough text, zone text)")
    t0 = time.perf_counter()
    cursor = con.execute("select strftime(pickup, '%Y-%m-%d %H:%M:%S'), distance, pu, payment_type, fare, tip, total from clean_trips")
    while True:
        chunk = cursor.fetchmany(200_000)
        if not chunk:
            break
        db.executemany("insert into clean_trips values (?,?,?,?,?,?,?)", chunk)
    db.executemany("insert into zones values (?,?,?)", con.execute("select id, borough, zone from zones").fetchall())
    db.commit()
    return db, time.perf_counter() - t0


def timed(run, repeats=3):
    """Run `run()` `repeats` times; return (rows from the last run, median seconds, all seconds)."""
    seconds, rows = [], None
    for _ in range(repeats):
        t0 = time.perf_counter()
        rows = run()
        seconds.append(time.perf_counter() - t0)
    return rows, statistics.median(seconds), seconds
