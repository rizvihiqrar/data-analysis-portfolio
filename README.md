# Data Analysis Portfolio

Seven small data-analysis projects in SQL and Python, each with tests. Every number below comes from a script in this repository.

| Card | What it answers | Proof number | Data |
|---|---|---|---|
| [1. Retail Sales Analysis](cards/retail_sales) | Do the books still balance after cleaning? | 41 unbalanced orders before, 0 after; $162,305.35 revenue ties out | Made up |
| [2. Conversion Funnel](cards/funnel) | Where do shoppers drop out, and can the counts be trusted? | 10.90% view to purchase; all 50 skipped-step sessions found | Made up |
| [3. A/B Test Evaluation](cards/ab_test) | Did moving a game gate change player retention? | 7-day retention -0.83 points, p = 0.0013 | Generated stand-in |
| [4. Customer Retention](cards/retention) | How many customers keep buying, month after month? | 4,338 customers; 23.6% buy again the next month; 149,217 of 541,909 rows removed first | Public (UC Irvine) |
| [5. Executive Sales Dashboard](cards/exec_dashboard) | Do the five numbers on the page match the source file? | 28 of 28 figures match; net sales $204,459,907.80 | Made up |
| 6 and 7 | Citi Bike operations and NYC taxi trips | Coming next | Public data |

## Run it

```
pip install -r requirements.txt
python -m pytest -q
python -m cards.retail_sales.run   # card 1
python -m cards.funnel.run         # card 2
python -m cards.ab_test.run        # card 3
```

CI runs the tests on every push. Tests use small made-up tables worked out by hand, plus seeded dirty rows, so they never need a download.

AI-drafted: Claude wrote the first version of this repository's code and text with me. I reviewed it, and every number comes from a script you can run.
