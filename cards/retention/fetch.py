"""Download the public Online Retail file (UC Irvine, CC BY 4.0) and save it as one CSV.

Source: https://archive.ics.uci.edu/dataset/352/online+retail
Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. Licence: CC BY 4.0.
About 24 MB. The raw files go to data/raw/, which git ignores: nothing from the file is committed except
the small result tables the analysis writes.
"""
import csv
import urllib.request
import zipfile
from pathlib import Path

from common.db import ROOT

URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
RAW = ROOT / "data" / "raw"
CSV = RAW / "online_retail.csv"


def fetch(force=False):
    if CSV.exists() and not force:
        return CSV
    RAW.mkdir(parents=True, exist_ok=True)
    zip_path = RAW / "online_retail.zip"
    if not zip_path.exists():
        urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(RAW)
    import openpyxl

    book = openpyxl.load_workbook(RAW / "Online Retail.xlsx", read_only=True)
    with CSV.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        for row in book.active.iter_rows(values_only=True):
            writer.writerow(["" if v is None else v for v in row])
    return CSV


if __name__ == "__main__":
    print(fetch())
