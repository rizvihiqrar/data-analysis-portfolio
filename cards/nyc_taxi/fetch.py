"""Download one month of public NYC yellow taxi trips (January 2024) and the zone lookup table.

Source: NYC Taxi and Limousine Commission trip record data,
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page (the files are published for public use).
About 48 MB of trips (2,964,624 rows) and a 12 KB lookup. The raw files go to data/raw/ (ignored by git);
only the answers and timings are committed.
"""
import urllib.request
from pathlib import Path

from common.db import ROOT

BASE = "https://d37ci6vzurychx.cloudfront.net"
RAW = ROOT / "data" / "raw"
TRIPS = RAW / "yellow_2024-01.parquet"
ZONES = RAW / "taxi_zone_lookup.csv"


def _get(url, target):
    if target.exists():
        return target
    RAW.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    urllib.request.urlretrieve(url, part)
    part.replace(target)
    return target


def fetch():
    _get(f"{BASE}/trip-data/yellow_tripdata_2024-01.parquet", TRIPS)
    _get(f"{BASE}/misc/taxi_zone_lookup.csv", ZONES)
    return TRIPS, ZONES


if __name__ == "__main__":
    print(fetch())
