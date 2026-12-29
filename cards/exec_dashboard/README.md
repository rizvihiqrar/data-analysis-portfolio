# Card 5: Executive Sales Dashboard

[← All cards](../../README.md) · ![Data: Mock](https://img.shields.io/badge/data-mock-lightgrey) ![Tests: 10](https://img.shields.io/badge/tests-10-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 28 of 28 figures match | Mock | 10 | `python -m cards.exec_dashboard.build && python -m cards.exec_dashboard.check` |

**Question:** can a manager read five numbers on one page, and can I prove the page matches its source?

**Data:** mock (`generate.py`, seed 21): 700 sales rows with segment, country, product, month, discount band and money in whole cents. It is not the Microsoft financial sample workbook the idea named.

**Not Power BI.** The idea asked for a Power BI dashboard. Power BI is a Windows desktop tool I cannot build or run here, so this card builds the dashboard as one self-contained HTML page (`results/dashboard.html`) from SQL. The check below does not depend on the tool, so the same check would work on a `.pbix` export.

**The five KPIs** (`results/kpi_definitions.md`): Gross Sales, Discounts, Net Sales, Profit, Profit Margin, each with a one-line meaning on the page.

**The data check** (`check.py`): reads the figures back out of the page and recomputes them from the CSV with exact decimals, with no SQL and no pandas. 28 figures are compared: 5 KPIs, 22 chart bars, and one rule that the segment bars add up to net sales. All 28 match (`results/dashboard_check.csv`).

**Answer:** net sales $204,459,907.80, profit $81,367,749.80, a 39.8% margin.

**Limits:** mock numbers; one year; no filters or drill-down on the page.

**Run it:** `python -m cards.exec_dashboard.build` then `python -m cards.exec_dashboard.check`. **Tests:** `tests/test_exec_dashboard.py` (10): three rows worked out by hand, the check passing, the check catching a wrong KPI, a wrong bar and a missing bar, and a loss-making country still getting a visible bar.
