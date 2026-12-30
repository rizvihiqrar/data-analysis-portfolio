# Technical guide

[← Back to overview](README.md)

How the eight cards are built, how to run them, where the data comes from, and what the limits are.

## Contents

- [How a card is built](#how-a-card-is-built)
- [Cards and tests](#cards-and-tests)
- [Run it](#run-it)
- [Where the data comes from](#where-the-data-comes-from)
- [Tests and CI](#tests-and-ci)
- [Limits](#limits)

## How a card is built

Every card follows the same path: get the data, check its quality first, answer the question in SQL, then prove the answer a second way.

| Stage | What happens | Where |
|---|---|---|
| Data | A script builds a mock table, builds a generated stand-in, or downloads a public file | `generate.py` or `fetch.py` in each card |
| Quality pass | Every row is kept or dropped for exactly one stated reason, so the counts add up to the file's row count | the card's `.sql` file |
| SQL answer | The question is answered in DuckDB, with small tested Python functions where the maths is not SQL (card 3) | `run.py`, `common/db.py` |
| Independent check | Cards 5 and 6 recompute the page's figures in plain Python and compare them with the page | `check.py` |
| Results | Small summary tables and pages, committed | `results/` in each card |

`common/db.py` holds the shared helpers: an in-memory DuckDB connection, a loader that registers pandas tables, and a runner for `.sql` files.

## Cards and tests

| Card | Folder | Tests |
|---|---|---|
| 1. Retail Sales | [cards/retail_sales](cards/retail_sales) | 6 |
| 2. Funnel | [cards/funnel](cards/funnel) | 7 |
| 3. A/B Test | [cards/ab_test](cards/ab_test) | 10 |
| 4. Retention | [cards/retention](cards/retention) | 11 |
| 5. Exec Dashboard | [cards/exec_dashboard](cards/exec_dashboard) | 10 |
| 6. Citi Bike | [cards/citibike](cards/citibike) | 11 |
| 7. NYC Taxi | [cards/nyc_taxi](cards/nyc_taxi) | 10 |
| 8. Feedback Themes | [cards/feedback_themes](cards/feedback_themes) | 22 |

The remaining test of the 88 is a smoke test in `tests/test_smoke.py`.

## Run it

Python 3.12. Cards 4, 6, and 7 download real public files, about 74 MB in all (Online Retail 24 MB, Citi Bike Jersey City 1.9 MB, NYC taxi 48 MB). Each downloads its file on the first run into `data/raw/`, which git ignores.

```bash
pip install -r requirements.txt
python -m pytest -q
python -m cards.retail_sales.run
python -m cards.funnel.run
python -m cards.ab_test.run
python -m cards.retention.run
python -m cards.exec_dashboard.build && python -m cards.exec_dashboard.check
python -m cards.citibike.run && python -m cards.citibike.check
python -m cards.nyc_taxi.run
python -m cards.feedback_themes.run
```

Pinned versions are in [requirements.txt](requirements.txt): DuckDB, pandas, NumPy, SciPy, matplotlib, openpyxl, and pytest.

## Where the data comes from

| Label | Meaning | Cards |
|---|---|---|
| Mock | A small table built by a script here, with dirty rows added on purpose | 1, 2, 5, 8 |
| Generated stand-in | Random data shaped like a real file that could not be downloaded | 3 |
| Public | A real file from the named source, never republished here | 4 (UC Irvine), 6 (Citi Bike), 7 (NYC TLC) |

Only summary tables are committed. Each card's README states its data source and use policy.

## Tests and CI

Tests use small tables worked out by hand, with one dirty row of each kind, so no test needs a download, even for cards 4, 6, and 7. [CI](.github/workflows/ci.yml) installs the pinned requirements on Python 3.12 and runs `python -m pytest -q` on every push to main and on every pull request.

## Limits

- Mock and generated data show that the method works; they say nothing about a real business.
- The public cards use one slice of a larger source (card 6 is one month for one city), and each README says how.
- The NYC Taxi timings are query time only, measured on one machine; they will differ elsewhere.
- Tests prove the code against hand-worked tables, not that a downloaded file is unchanged upstream.
