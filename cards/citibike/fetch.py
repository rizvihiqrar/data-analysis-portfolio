"""Download one month of public Citi Bike trip records (Jersey City, January 2024).

Source: https://s3.amazonaws.com/tripdata/index.html (Citi Bike System Data, operated by Lyft Bikes and Scooters, LLC
for NYC DOT). The data is shared under the Citi Bike Data License Agreement: it holds no rider names or account
details, and this project makes no attempt to identify any rider. The raw file is 1.9 MB zipped, goes to
data/raw/ (ignored by git) and is not republished here; only summary tables are committed.

Why Jersey City: the New York City files are 370 MB or more a month. The Jersey City file is a real, complete
slice of the same system, small enough to download anywhere.
"""
import urllib.request
import zipfile
from pathlib import Path

from common.db import ROOT

URL = "https://s3.amazonaws.com/tripdata/JC-202401-citibike-tripdata.csv.zip"
RAW = ROOT / "data" / "raw"
CSV = RAW / "JC-202401-citibike-tripdata.csv"


def fetch():
    if CSV.exists():
        return CSV
    RAW.mkdir(parents=True, exist_ok=True)
    zip_path = RAW / "jc_202401.zip"
    if zip_path.exists() and not zipfile.is_zipfile(zip_path):
        zip_path.unlink()
    if not zip_path.exists():
        part = zip_path.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        part.replace(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        data = z.read(CSV.name)  # only the CSV, not the macOS resource file beside it
    part_csv = CSV.with_suffix(".part")
    part_csv.write_bytes(data)
    part_csv.replace(CSV)
    return CSV


if __name__ == "__main__":
    print(fetch())
