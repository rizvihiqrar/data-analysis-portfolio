# NYC taxi summary

- Rows: 2,964,624; kept 2,869,610 after the quality pass
  - impossible distance: 56,600
  - fare not positive: 38,340
  - drop-off before pickup: 56
  - pickup outside January 2024: 18
- Loading the cleaned rows: DuckDB 0.31 s, SQLite 12.6 s
- Machine: Windows AMD64, 8 logical processors, Python 3.12.10

| Question | A DuckDB on the Parquet file | B DuckDB on a loaded table | C SQLite, plain table |
|---|---:|---:|---:|
| Q1 Average total fare by pickup hour | 0.172 s | 0.014 s | 3.882 s |
| Q2 Ten busiest pickup zones | 0.285 s | 0.057 s | 4.780 s |
| Q3 Card tip share by trip distance | 0.230 s | 0.037 s | 2.248 s |

All three engines gave the same answers to every question: yes
