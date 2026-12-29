# Card 7: NYC Taxi Analytics

[← All cards](../../README.md) · ![Data: Public](https://img.shields.io/badge/data-public-blue) ![Tests: 10](https://img.shields.io/badge/tests-10-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| DuckDB 10 to 17 times faster; identical answers | Public | 10 | `python -m cards.nyc_taxi.run` |

**Question:** how much faster is a column-store engine (DuckDB) than a plain row-store database (SQLite) on three real questions about a few million taxi trips, and do they give the same answers?

**Data: real and public.** NYC Taxi and Limousine Commission yellow taxi trips for January 2024: 2,964,624 rows in one 48 MB Parquet file, plus a 12 KB zone lookup. `fetch.py` downloads both into `data/raw/`, which git ignores.

**The quality pass** gives every row one reason, so the counts add up to 2,964,624: kept 2,869,610; impossible distance 56,600; fare not positive 38,340; drop-off before pickup 56; pickup outside January 2024 18 (one is dated 2002).

**Three questions** (`engines.py`): (1) average total fare by pickup hour; (2) the ten busiest pickup zones; (3) average tip as a share of the fare for card trips, by distance band (cash tips are not recorded, so cash is left out).

**Three engines:** A, DuckDB reading the Parquet file directly; B, DuckDB with the cleaned rows in a table; C, SQLite with the same rows in a plain table and no index.

**Answers** (`results/`): the busiest zone is Midtown Center (140,139 trips); short card trips tip the most (31.6% of the fare under one mile, 21.3% at 3 to 10 miles). All three engines gave identical answers to all three questions.

**Timings** (median of three runs, `results/timings.csv` and `timings.png`):

| Question | A: DuckDB on Parquet | B: DuckDB on a table | C: SQLite |
|---|---:|---:|---:|
| Fare by hour | 0.35 s | 0.02 s | 5.93 s |
| Busiest zones | 0.88 s | 0.08 s | 8.88 s |
| Tip by distance | 0.32 s | 0.05 s | 3.35 s |

Read these as query time only. Column A also re-runs the cleaning rules on the raw file for every query, while columns B and C start from rows that were already cleaned; loading the cleaned rows took 0.8 s in DuckDB and 22.5 s in SQLite, which is not in the table. Counting the load, SQLite is much closer than the table suggests for a single question.

**Limits:** timings come from one Windows machine with 8 logical processors and move with the machine, so the tests never assert a speed; SQLite with the right indexes would do better on some lookups, though not on questions that read every row; one month of one taxi type.

**Run it:** `python -m cards.nyc_taxi.run` (downloads 48 MB on first run; about 90 seconds). **Tests:** `tests/test_nyc_taxi.py` (10): twelve hand-made trips in a small Parquet file with the three questions worked out by hand on every engine, one dirty row of each kind, agreement between engines (allowing a rounding step), a folder name with an apostrophe, and the committed real-run files adding up.
