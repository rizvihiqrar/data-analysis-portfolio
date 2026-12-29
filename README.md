# Data Analysis Portfolio

Seven small data-analysis projects in SQL and Python, each with tests. Every number below comes from a script in this repository.

| Card | What it answers | Proof number | Data |
|---|---|---|---|
| [1. Retail Sales](cards/retail_sales) | Do the books still balance after cleaning? | 41 unbalanced orders before, 0 after; $162,305.35 revenue ties out | Made&nbsp;up |
| [2. Funnel](cards/funnel) | Where do shoppers drop out, and can the counts be trusted? | 10.90% view to purchase; all 50 skipped-step sessions found | Made&nbsp;up |
| [3. A/B Test](cards/ab_test) | Did moving a game gate change player retention? | 7-day retention -0.83 percentage points, p = 0.0013 (statistically clear, but a small change) | Generated&nbsp;stand-in |
| [4. Retention](cards/retention) | How many customers keep buying, month after month? | 4,338 customers; 19.9% buy again the next month; 149,217 of 541,909 rows removed first | Public&nbsp;(UC&nbsp;Irvine) |
| [5. Exec Dashboard](cards/exec_dashboard) | Do the five numbers on the page match the source file? | 28 of 28 figures match; net sales $204,459,907.80 | Made&nbsp;up |
| [6. Citi Bike](cards/citibike) | Where and when do bike trips happen? | 49,217 trips from 89 stations; busiest hour 5 p.m.; 69 of 69 page figures match an independent check | Public&nbsp;(Citi&nbsp;Bike) |
| [7. NYC Taxi](cards/nyc_taxi) | How much faster is DuckDB than a plain database on 2.9 million trips? | Query time only: DuckDB is 10 to 17 times faster than SQLite straight off the file and 69 to 267 times faster on a loaded table; identical answers | Public&nbsp;(NYC&nbsp;TLC) |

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
```

CI runs the tests on every push. Tests use small tables worked out by hand, with one dirty row of each kind, so they never need a download, even for cards 4, 6, and 7.

AI-drafted: Claude wrote the first version of this repository's code and text with me. I reviewed it, and every number comes from a script you can run.
