# Card 6: Citi Bike Operations Dashboard

[← All cards](../../README.md) · ![Data: Public](https://img.shields.io/badge/data-public-blue) ![Tests: 11](https://img.shields.io/badge/tests-11-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 49,217 trips from 89 stations; 69 of 69 figures match | Public | 11 | `python -m cards.citibike.run && python -m cards.citibike.check` |

**Question:** where do bike trips start, how long are they, and when is the system busiest?

**Data: real and public.** One month of Citi Bike trip records for Jersey City, January 2024 (50,661 rows), from the public system data at `s3.amazonaws.com/tripdata`. `fetch.py` downloads it (1.9 MB) into `data/raw/`, which git ignores. I used the Jersey City file because the New York City files are 370 MB or more a month; it is a real, complete slice of the same system.

**Data use policy.** The data is shared under the Citi Bike Data License Agreement. It has no rider names or account details, nothing here tries to identify a rider, and the raw trip file is not republished: this repository holds summary tables and one page of summary figures only. The page says so too.

**What the SQL does** (`trips.sql`, DuckDB): a quality pass in which every row gets one reason and the counts add up to 50,661 (under one minute 1,273; missing station 168; over a day 3; kept 49,217), then trips by hour and by day, the ten busiest stations, rider types, and a station list for the map.

**Answer (see `results/operations_summary.md` and `results/operations.html`):** 49,217 trips from 89 stations; median trip 5.47 minutes; busiest hour 5 p.m. (4,857 trips); busiest station Hoboken Terminal - River St & Hudson Pl (2,649 trips). Members take 84% of trips.

**The map** is a plain SVG scatter of station positions (no map tiles, no outside services); a bigger dot means more trips started there. Four far-off stations (114 trips, 0.2% of the total, one of them a single trip) would squash the main cluster into a corner, so they are left off the map and the page says how many and how many trips. The ten busiest stations are also listed in a table, so the map is not the only way to read the answer.

**The independent check** (`check.py`): rewrites the cleaning rules a second time in plain Python (no SQL) from the raw CSV, then compares 69 figures (4 tiles, 24 hours, 31 days, 10 stations) with the page. All 69 match (`results/page_check.csv`).

**Limits:** one month, one city; a trip under a minute is dropped as a likely undock-and-redock, which is a judgement; the dot map has no streets.

**Run it:** `python -m cards.citibike.run` then `python -m cards.citibike.check`. **Tests:** `tests/test_citibike.py` (11): ten trips worked out by hand with one dirty row of each kind, ties for the busiest hour, the independent check agreeing with the page and catching a changed or missing figure, the data-use wording on the page, far-off stations left off the map and counted, and the committed real-run files adding up.
