from pathlib import Path

import duckdb
import pandas as pd
import pytest

from cards.nyc_taxi import engines
from cards.nyc_taxi.run import analyse, normalise, rows_close

RESULTS = Path(__file__).resolve().parent.parent / "cards" / "nyc_taxi" / "results"

TRIPS = [
    # pickup, dropoff, distance, PU zone, payment type (1 card, 2 cash), fare, tip, total
    ("2024-01-05 08:10:00", "2024-01-05 08:30:00", 0.5, 4, 1, 10.0, 2.0, 13.0),
    ("2024-01-05 08:40:00", "2024-01-05 09:00:00", 2.0, 4, 1, 20.0, 4.0, 25.0),
    ("2024-01-05 08:50:00", "2024-01-05 09:10:00", 5.0, 7, 2, 30.0, 0.0, 33.0),
    ("2024-01-06 17:00:00", "2024-01-06 17:20:00", 12.0, 7, 1, 40.0, 8.0, 50.0),
    ("2024-01-06 17:30:00", "2024-01-06 17:50:00", 0.8, 4, 1, 5.0, 0.5, 6.0),
    # one dirty row of each kind
    ("2002-12-31 22:59:39", "2002-12-31 23:10:00", 1.0, 4, 1, 8.0, 1.0, 9.0),  # pickup outside January 2024
    ("2024-01-07 10:00:00", "2024-01-07 09:00:00", 1.0, 4, 1, 8.0, 1.0, 9.0),  # drop-off before pickup
    ("2024-01-07 11:00:00", "2024-01-07 11:10:00", 1.0, 4, 1, 0.0, 0.0, 0.0),  # fare not positive
    ("2024-01-07 12:00:00", "2024-01-07 12:10:00", 0.0, 4, 1, 8.0, 1.0, 9.0),  # distance zero
    ("2024-01-07 13:00:00", "2024-01-07 13:10:00", 250.0, 4, 1, 8.0, 1.0, 9.0),  # impossible distance
]


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    folder = tmp_path_factory.mktemp("taxi")
    parquet, zones = folder / "trips.parquet", folder / "zones.csv"
    con = duckdb.connect()
    con.execute(
        "create table t (tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp, trip_distance double, "
        "PULocationID integer, payment_type bigint, fare_amount double, tip_amount double, total_amount double)"
    )
    con.executemany("insert into t values (?,?,?,?,?,?,?,?)", TRIPS)
    con.execute(f"copy t to '{parquet.as_posix()}' (format parquet)")
    zones.write_text('"LocationID","Borough","Zone","service_zone"\n4,"Manhattan","Alphabet City","Yellow Zone"\n7,"Queens","Astoria","Boro Zone"\n', encoding="utf-8")
    return parquet, zones, folder


@pytest.fixture(scope="module")
def result(files):
    parquet, zones, folder = files
    return analyse(parquet, zones, sqlite_path=folder / "t.sqlite", repeats=1)


def test_quality_pass_counts_each_kind_once(result):
    q = dict(zip(result["quality"]["reason"], result["quality"]["rows"]))
    assert q == {"kept": 5, "impossible distance": 2, "pickup outside January 2024": 1, "drop-off before pickup": 1, "fare not positive": 1}
    assert sum(q.values()) == len(TRIPS)


def test_q1_by_hand_on_every_engine(result):
    for engine, rows in result["answers"]["Q1 Average total fare by pickup hour"].items():
        assert rows == [(8, 3, 23.67), (17, 2, 28.0)], engine  # (13 + 25 + 33) / 3 and (50 + 6) / 2


def test_q2_by_hand_on_every_engine(result):
    for engine, rows in result["answers"]["Q2 Ten busiest pickup zones"].items():
        assert rows == [("Alphabet City", "Manhattan", 3), ("Astoria", "Queens", 2)], engine


def test_q3_by_hand_on_every_engine(result):
    # card trips only: 0.5 mi and 0.8 mi tip 20% and 10%; 2 mi tips 20%; 12 mi tips 20%; the cash trip is left out
    for engine, rows in result["answers"]["Q3 Card tip share by trip distance"].items():
        assert rows == [("1 under 1 mile", 2, 15.0), ("2 1 to 3 miles", 1, 20.0), ("4 10 miles or more", 1, 20.0)], engine


def test_all_three_engines_agree_and_every_timing_is_recorded(result):
    assert all(result["agree"].values())
    t = result["timings"]
    assert len(t) == 9 and (t["median_seconds"] > 0).all()
    assert set(t["engine"]) == {"A DuckDB on the Parquet file", "B DuckDB on a loaded table", "C SQLite, plain table"}


def test_normalise_rounds_floats_only():
    assert normalise([(1, "a", 2.345678)]) == [(1, "a", 2.35)]


def test_each_engine_has_its_own_hour_function():
    assert "strftime" in engines.sql_for("Q1 Average total fare by pickup hour", "sqlite", "clean_trips")
    assert "hour(pickup)" in engines.sql_for("Q1 Average total fare by pickup hour", "duckdb", "clean_trips")


def test_committed_real_run_still_adds_up():
    quality = pd.read_csv(RESULTS / "quality_pass.csv").set_index("reason")["rows"]
    assert quality.sum() == 2_964_624  # every row of the public file got exactly one reason
    timings = pd.read_csv(RESULTS / "timings.csv")
    assert len(timings) == 9 and (timings["median_seconds"] > 0).all()
    assert "same answers to every question: yes" in (RESULTS / "taxi_summary.md").read_text(encoding="utf-8")
    assert pd.read_csv(RESULTS / "q2_top_zones.csv")["trips"].is_monotonic_decreasing


def test_answers_agree_when_they_differ_by_a_rounding_step_but_not_more():
    assert rows_close([("a", 1, 25.58)], [("a", 1, 25.59)])
    assert not rows_close([("a", 1, 25.58)], [("a", 1, 25.70)])
    assert not rows_close([("a", 1, 25.58)], [("b", 1, 25.58)])
    assert not rows_close([("a", 1, 25.58)], [("a", 1, 25.58), ("c", 2, 1.0)])


def test_a_path_with_an_apostrophe_still_works(tmp_path):
    folder = tmp_path / "O'Neil data"
    folder.mkdir()
    parquet, zones = folder / "trips.parquet", folder / "zones.csv"
    con = duckdb.connect()
    con.execute(
        "create table t (tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp, trip_distance double, "
        "PULocationID integer, payment_type bigint, fare_amount double, tip_amount double, total_amount double)"
    )
    con.executemany("insert into t values (?,?,?,?,?,?,?,?)", TRIPS[:5])
    con.execute(f"copy t to '{parquet.as_posix().replace(chr(39), chr(39) * 2)}' (format parquet)")
    zones.write_text('"LocationID","Borough","Zone","service_zone"\n4,"Manhattan","Alphabet City","Yellow Zone"\n7,"Queens","Astoria","Boro Zone"\n', encoding="utf-8")
    r = analyse(parquet, zones, sqlite_path=folder / "t.sqlite", repeats=1)
    assert all(r["agree"].values())
