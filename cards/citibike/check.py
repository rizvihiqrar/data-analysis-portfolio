"""Check the operations page against the raw trip file, without SQL.

The cleaning rules are written a second time here in plain Python (csv and datetime). The page's figures are read
back out of its data- attributes and compared. Exit code 1 means a mismatch.
"""
import csv
import re
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
FMT = "%Y-%m-%d %H:%M:%S"


def kept_trips(path):
    """Yield (start, minutes, station) for each trip that passes the quality rules, and count the rest."""
    kept, dropped = [], Counter()
    with Path(path).open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                start, end = datetime.strptime(row["started_at"], FMT), datetime.strptime(row["ended_at"], FMT)
            except ValueError:
                dropped["unreadable time"] += 1
                continue
            station_a, station_b = row["start_station_name"].strip(), row["end_station_name"].strip()
            seconds = (end - start).total_seconds()
            if end < start:
                dropped["ends before it starts"] += 1
            elif not station_a or not station_b:
                dropped["missing station"] += 1
            elif not row["start_lat"].strip() or not row["start_lng"].strip():
                dropped["missing position"] += 1
            elif seconds < 60:
                dropped["under one minute"] += 1
            elif seconds > 86400:
                dropped["over a day"] += 1
            else:
                kept.append((start, seconds / 60.0, station_a))
    return kept, dropped


def source_figures(path):
    kept, dropped = kept_trips(path)
    by_hour = Counter(t[0].hour for t in kept)
    by_day = Counter(t[0].strftime("%Y-%m-%d") for t in kept)
    stations = Counter(t[2] for t in kept)
    top_hour = min(by_hour, key=lambda h: (-by_hour[h], h))
    return {
        "kpis": {
            "trips": len(kept),
            "median_minutes": round(statistics.median(t[1] for t in kept), 2),
            "start_stations": len(stations),
            "busiest_hour": top_hour,
        },
        "Trips By Hour": {str(h): n for h, n in by_hour.items()},
        "Trips By Day": dict(by_day),
        # ties for a place are broken by name, the same order the SQL uses (trips, then station name)
        "Top Stations": dict(sorted(stations.items(), key=lambda kv: (-kv[1], kv[0]))[:10]),
        "dropped": dict(dropped),
    }


def page_figures(path):
    text = Path(path).read_text(encoding="utf-8")
    kpis = {k: float(v) for k, v in re.findall(r'data-kpi="(\w+)" data-value="([-\d.]+)"', text)}
    charts = {}
    for title, label, value in re.findall(r'data-chart="([^"]+)" data-label="([^"]+)" data-value="(\d+)"', text):
        charts.setdefault(title, {})[label.replace("&amp;", "&").replace("&#x27;", "'")] = int(value)
    return kpis, charts


def check(csv_path, html_path):
    src = source_figures(csv_path)
    kpis, charts = page_figures(html_path)
    rows = []
    for key, source in src["kpis"].items():
        shown = kpis.get(key)
        rows.append((key, shown, source, shown is not None and abs(shown - source) < 0.005))
    for title in ("Trips By Hour", "Trips By Day", "Top Stations"):
        source, shown = src[title], charts.get(title, {})
        for label in sorted(set(source) | set(shown)):
            rows.append((f"{title}: {label}", shown.get(label), source.get(label), shown.get(label) == source.get(label)))
    return rows


def main(csv_path=None):
    from cards.citibike.fetch import fetch

    rows = check(csv_path or fetch(), RESULTS / "operations.html")
    import csv as csvmod

    with (RESULTS / "page_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csvmod.writer(f)
        w.writerow(["figure", "on the page", "from the source file", "match"])
        for what, shown, source, ok in rows:
            w.writerow([what, shown, source, "yes" if ok else "NO"])
    bad = [r for r in rows if not r[3]]
    print(f"{len(rows)} figures checked, {len(bad)} do not match")
    for what, shown, source, _ in bad[:10]:
        print(f"  {what}: page {shown}, source {source}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
