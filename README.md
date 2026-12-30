[![Data Analysis Portfolio: eight small projects, tests on every one](docs/assets/banner.svg)](cards)

# Data Analysis Portfolio

[![CI](https://github.com/rizvihiqrar/data-analysis-portfolio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rizvihiqrar/data-analysis-portfolio/actions/workflows/ci.yml)
[![Tests: 88](https://img.shields.io/badge/tests-88-brightgreen)](TECHNICAL.md#tests-and-ci)

Eight small data-analysis projects in SQL and Python. Each one asks a single question, checks the quality of its data first, answers in DuckDB, and proves the answer a second way. Every number comes from a script in this repository, and 88 tests run on every push (see [the eight cards](#the-eight-cards)).

**[Technical guide →](TECHNICAL.md)**

## Start here

- **What it is:** eight data-analysis cards, each with one question, one proof number, and tests.
- **Open first:** [Retail Sales](cards/retail_sales), where 41 unbalanced orders become 0 after cleaning.
- **Run it:** `pip install -r requirements.txt`, then `python -m pytest -q` (see [Run it](#run-it)).

| | | | |
|---|---|---|---|
| [1. Retail Sales](cards/retail_sales) | [2. Funnel](cards/funnel) | [3. A/B Test](cards/ab_test) | [4. Retention](cards/retention) |
| [5. Exec Dashboard](cards/exec_dashboard) | [6. Citi Bike](cards/citibike) | [7. NYC Taxi](cards/nyc_taxi) | [8. Feedback Themes](cards/feedback_themes) |

## The eight cards

Each card asks one question, shows one proof number, and says plainly whether its data is mock, a generated stand-in, or a real public file.

| Card | What it answers | Proof number | Data |
|---|---|---|---|
| [1. Retail Sales](cards/retail_sales) | Do the books still balance after cleaning? | 41 unbalanced orders before, 0 after; $162,305.35 revenue ties out | Mock |
| [2. Funnel](cards/funnel) | Where do shoppers drop out, and can the counts be trusted? | 10.90% view to purchase; all 50 skipped-step sessions found | Mock |
| [3. A/B Test](cards/ab_test) | Did moving a game gate change player retention? | 7-day retention -0.83 percentage points, p = 0.0013 (statistically clear, but a small change) | Generated&nbsp;stand-in |
| [4. Retention](cards/retention) | How many customers keep buying, month after month? | 4,338 customers; 19.9% buy again the next month; 149,217 of 541,909 rows removed first | Public&nbsp;(UC&nbsp;Irvine) |
| [5. Exec Dashboard](cards/exec_dashboard) | Do the five numbers on the page match the source file? | 28 of 28 figures match; net sales $204,459,907.80 | Mock |
| [6. Citi Bike](cards/citibike) | Where and when do bike trips happen? | 49,217 trips from 89 stations; busiest hour 5 p.m.; 69 of 69 page figures match an independent check | Public&nbsp;(Citi&nbsp;Bike) |
| [7. NYC Taxi](cards/nyc_taxi) | How much faster is DuckDB than a plain database on 2.9 million trips? | Query time only: DuckDB is 10 to 17 times faster than SQLite straight off the file and 69 to 267 times faster on a loaded table; identical answers | Public&nbsp;(NYC&nbsp;TLC) |
| [8. Feedback Themes](cards/feedback_themes) | Can an AI grouping of customer comments be trusted: every comment once, every theme on the list, every quote real? | 240 of 240 comments assigned once to a listed theme (231 agree with the answer key); 20 of 20 built-in faults found | Mock |

**Data labels:** *Mock* is a small table built by a script here, with dirty rows added on purpose. *Generated stand-in* is random data shaped like a real file that could not be downloaded. *Public* is a real file from the named source, never republished here.

## How the cards fit

Every card follows the same path: get the data, check its quality first, answer the question in SQL, then prove the answer with a second check.

```mermaid
flowchart LR
    A["Data<br/>mock, stand-in, or public"] --> B["Quality pass<br/>every row gets one reason"]
    B --> C["SQL answer<br/>DuckDB"]
    C --> D["Independent check<br/>or hand-worked test"]
    D --> E["Result tables<br/>committed in results/"]
```

<details>
<summary><b>What each stage means</b></summary>

- **Quality pass:** every row is kept or dropped for exactly one stated reason, so the counts add up to the file's row count.
- **SQL answer:** the question is answered in DuckDB, with small tested Python functions where the maths is not SQL (card 3).
- **Independent check:** cards 5 and 6 recompute the page's figures a second way, in plain Python, and compare them with the page.
- **Tests:** small tables worked out by hand, with one dirty row of each kind, so no test needs a download.

</details>

## Run it

Cards 4, 6, and 7 download real public files, about 74 MB in all (Online Retail 24 MB, Citi Bike Jersey City 1.9 MB, NYC taxi 48 MB). Each downloads its file on the first run into `data/raw/`, which git ignores, and only summary tables are committed.

```
pip install -r requirements.txt
python -m pytest -q
python -m cards.retail_sales.run   # card 1
python -m cards.funnel.run         # card 2
python -m cards.ab_test.run        # card 3
python -m cards.retention.run      # card 4 (downloads 24 MB)
python -m cards.exec_dashboard.build && python -m cards.exec_dashboard.check   # card 5
python -m cards.citibike.run && python -m cards.citibike.check   # card 6 (downloads 1.9 MB)
python -m cards.nyc_taxi.run       # card 7 (downloads 48 MB)
python -m cards.feedback_themes.run   # card 8
```

CI runs the tests on every push. Tests use small tables worked out by hand, with one dirty row of each kind, so they never need a download, even for cards 4, 6, and 7.

---

AI-drafted: Claude wrote the first version of this repository's code and text with me. I reviewed it, and every number comes from a script you can run.
