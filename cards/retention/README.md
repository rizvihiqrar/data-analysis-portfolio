# Card 4: Customer Retention Analysis

[← All cards](../../README.md) · ![Data: Public](https://img.shields.io/badge/data-public-blue) ![Tests: 11](https://img.shields.io/badge/tests-11-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 4,338 customers; 19.9% buy again next month | Public | 11 | `python -m cards.retention.run` |

**Question:** of the customers who buy in a given month, how many are still buying one, three and six months later?

**Data: real and public.** The Online Retail file from the UC Irvine Machine Learning Repository (Chen, D., 2015, CC BY 4.0): 541,909 invoice lines from a UK online gift shop, December 2010 to December 2011. `fetch.py` downloads it (24 MB) into `data/raw/`, which git ignores; only the small result tables are committed.

**What the SQL does** (`quality.sql`, `cohorts.sql`, run in DuckDB):
1. Quality pass first. Every row gets exactly one reason, so the counts add up to 541,909: cancelled orders (9,288), missing customer id (134,697), repeated rows (5,192), bad quantity or price (40). Kept: 392,692 rows.
2. Cohorts: each customer belongs to the month of their first purchase. For each cohort, count who bought again k months later.
3. Segments: one-time, repeat (2 to 4 orders) and frequent (5 or more) customers, and United Kingdom against other countries.

**Answer (see `results/retention_summary.md` and `cohort_retention.png`):** 4,338 customers. On average 19.9% of a cohort buys again the next month, 22.7% three months later and 25.1% six months later. The 1,114 frequent customers are 26% of customers and 71% of revenue.

**Limits:** December 2010 is left out of the matrix, chart and averages: the file starts that month, so that cohort mixes customers who already existed with new ones, and the file cannot tell them apart (its 885 customers still count in the 4,338 total); one shop and one year; the last month (December 2011) stops on the 9th, so it is left out of every retention figure; a customer who buys twice in one month counts once; the 25% of rows with no customer id cannot be followed, so they are out.

**Run it:** `python -m cards.retention.run` (downloads on first run). **Tests:** `tests/test_retention.py` (11): ten rows worked out by hand with one dirty row of each kind, cohort sizes, the retention matrix, averages that skip unseen months, segment totals, the first month left out of the matrix and averages, a month counted partial unless the data reaches its last day, and a check that the committed real-run files still add up to 541,909 rows.
