# Card 1: Retail Sales Analysis

[← All cards](../../README.md) · ![Data: Mock](https://img.shields.io/badge/data-mock-lightgrey) ![Tests: 6](https://img.shields.io/badge/tests-6-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 41 unbalanced orders to 0 | Mock | 6 | `python -m cards.retail_sales.run` |

**Question:** after cleaning a messy shop database, do the books still balance, and what do the KPIs say?

**Data:** mock (`generate.py`, seed 7): 300 customers, 1,200 orders, five linked tables. The clean data balances to the cent. The generator then adds 90 dirty rows on top: 40 messy city spellings, 25 repeated item lines, 15 lines with a zero or negative quantity, 10 lines for a product that does not exist.

**What the SQL does** (`clean.sql`, `reconcile.sql`, `kpi.sql`, run in DuckDB):
1. Check every order: stored total = sum of item lines = sum of payments (in whole cents).
2. Clean: trim and fix city case, drop repeated lines, drop non-positive quantities, drop lines with an unknown product.
3. Check again, then compute the KPIs.

**Answer (see `results/kpi_summary.md`):**

| | Before cleaning | After cleaning |
|---|---:|---:|
| Orders that do not balance | 41 | 0 |

Revenue $162,305.35 from 1,200 orders; the category totals add up to the same figure. Average order $135.25. Kitchen is the top category.

**Limits:** the data is mock, so the KPIs describe nothing real. Dedupe treats two lines with the same order, product, quantity and price as a repeat, which is right here because each order has one line per product.

**Run it:** `python -m cards.retail_sales.run`. **Tests:** `tests/test_retail_sales.py` (6): a three-order table checked by hand, every built-in dirty row removed, balance before and after, totals equal to the generator's ground truth.
