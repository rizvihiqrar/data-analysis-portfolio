# NYC taxi summary

- Rows: 2,964,624; kept 2,869,610 after the quality pass
  - impossible distance: 56,600
  - fare not positive: 38,340
  - drop-off before pickup: 56
  - pickup outside January 2024: 18
- Loading the cleaned rows: DuckDB 0.76 s, SQLite 22.5 s
- Machine: Windows AMD64, 8 logical processors, Python 3.12.10

| Question | A DuckDB on the Parquet file | B DuckDB on a loaded table | C SQLite, plain table |
|---|---:|---:|---:|
| Q1 Average total fare by pickup hour | 0.353 s | 0.022 s | 5.931 s |
| Q2 Ten busiest pickup zones | 0.879 s | 0.079 s | 8.875 s |
| Q3 Card tip share by trip distance | 0.318 s | 0.048 s | 3.353 s |

All three engines gave the same answers to every question: yes
