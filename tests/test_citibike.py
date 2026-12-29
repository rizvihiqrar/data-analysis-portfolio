from pathlib import Path

import pandas as pd
import pytest

from cards.citibike.check import check, source_figures
from cards.citibike.run import analyse, busiest_hour, map_note, page, svg_map, visible_stations

COLUMNS = ["ride_id", "rideable_type", "started_at", "ended_at", "start_station_name", "start_station_id", "end_station_name", "end_station_id", "start_lat", "start_lng", "end_lat", "end_lng", "member_casual"]
RESULTS = Path(__file__).resolve().parent.parent / "cards" / "citibike" / "results"


def row(ride, start, end, a="Grove St", b="Hamilton Park", lat="40.7194", lng="-74.0431", kind="member"):
    return (ride, "classic_bike", start, end, a, "S1", b, "S2", lat, lng, "40.72", "-74.04", kind)


def hand_made():
    rows = [
        row("r1", "2024-01-01 08:10:00", "2024-01-01 08:20:00"),  # 10 minutes
        row("r2", "2024-01-01 08:30:00", "2024-01-01 08:35:00", kind="casual"),  # 5
        row("r3", "2024-01-01 09:00:00", "2024-01-01 09:15:00", a="Newport", lat="40.7267", lng="-74.0335"),  # 15
        row("r4", "2024-01-01 17:00:00", "2024-01-01 17:06:00"),  # 6
        row("r5", "2024-01-02 17:30:00", "2024-01-02 17:45:00", a="Newport", lat="40.7267", lng="-74.0335", kind="casual"),  # 15
        # one dirty row of each kind
        row("d1", "2024-01-03 10:00:00", "2024-01-03 09:00:00"),  # ends before it starts
        row("d2", "2024-01-03 10:00:00", "2024-01-03 10:00:30"),  # under one minute
        row("d3", "2024-01-03 11:00:00", "2024-01-03 11:10:00", b=""),  # missing end station
        row("d4", "2024-01-03 12:00:00", "2024-01-04 13:00:00"),  # 25 hours
        row("d5", "2024-01-03 13:00:00", "2024-01-03 13:10:00", lat=""),  # missing position
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


@pytest.fixture(scope="module")
def result():
    return analyse(hand_made())


def test_quality_pass_counts_each_kind_once(result):
    q = dict(zip(result["quality"]["reason"], result["quality"]["rows"]))
    assert q == {"kept": 5, "ends before it starts": 1, "under one minute": 1, "missing station": 1, "over a day": 1, "missing position": 1}
    assert sum(q.values()) == result["rows"] == 10


def test_kpis_by_hand(result):
    k = result["kpis"]
    assert k["trips"] == 5
    assert k["median_minutes"] == 10.0  # 5, 6, 10, 15, 15
    assert k["average_minutes"] == 10.2
    assert k["start_stations"] == 2


def test_busiest_hour_ties_go_to_the_earlier_hour(result):
    # 8 o'clock and 17 o'clock both have two trips
    assert busiest_hour(result) == (8, 2)
    assert dict(zip(result["by_hour"]["hour"], result["by_hour"]["trips"])) == {8: 2, 9: 1, 17: 2}


def test_stations_days_and_riders_by_hand(result):
    assert dict(zip(result["top_stations"]["station"], result["top_stations"]["trips"])) == {"Grove St": 3, "Newport": 2}
    assert dict(zip(result["by_day"]["day"].astype(str), result["by_day"]["trips"])) == {"2024-01-01": 4, "2024-01-02": 1}
    assert dict(zip(result["by_rider"]["rider_type"], result["by_rider"]["trips"])) == {"member": 3, "casual": 2}


def test_map_has_one_dot_per_station(result):
    svg = svg_map(result["stations"])
    assert svg.count("<circle") == 2
    assert 'aria-label="Map of 2 stations' in svg


def write(tmp_path):
    csv_path, html_path = tmp_path / "trips.csv", tmp_path / "operations.html"
    hand_made().to_csv(csv_path, index=False)
    html_path.write_text(page(analyse(hand_made())), encoding="utf-8")
    return csv_path, html_path


def test_independent_check_agrees_with_the_page(tmp_path):
    rows = check(*write(tmp_path))
    assert rows and all(ok for *_, ok in rows)
    assert source_figures(tmp_path / "trips.csv")["dropped"] == {
        "ends before it starts": 1, "under one minute": 1, "missing station": 1, "over a day": 1, "missing position": 1,
    }


def test_check_catches_a_changed_figure(tmp_path):
    csv_path, html_path = write(tmp_path)
    html_path.write_text(html_path.read_text(encoding="utf-8").replace('data-kpi="trips" data-value="5"', 'data-kpi="trips" data-value="6"'), encoding="utf-8")
    assert "trips" in [what for what, _, _, ok in check(csv_path, html_path) if not ok]


def test_check_catches_a_missing_hour(tmp_path):
    csv_path, html_path = write(tmp_path)
    text = html_path.read_text(encoding="utf-8").replace('data-label="9" data-value="1"', 'data-label="19" data-value="1"')
    html_path.write_text(text, encoding="utf-8")
    bad = [what for what, _, _, ok in check(csv_path, html_path) if not ok]
    assert "Trips By Hour: 9" in bad and "Trips By Hour: 19" in bad


def test_page_states_the_data_use_terms():
    text = page(analyse(hand_made()))
    assert "Citi Bike Data License Agreement" in text and "identify a rider" in text


def test_committed_real_run_still_adds_up():
    quality = pd.read_csv(RESULTS / "quality_pass.csv").set_index("reason")["rows"]
    assert quality.sum() == 50_661 and quality["kept"] == 49_217
    assert pd.read_csv(RESULTS / "trips_by_hour.csv")["trips"].sum() == 49_217
    assert pd.read_csv(RESULTS / "trips_by_day.csv")["trips"].sum() == 49_217
    assert (pd.read_csv(RESULTS / "page_check.csv")["match"] == "yes").all()


def test_far_off_stations_are_left_off_the_map_and_counted():
    near = [(f"S{i}", 100 + i, 40.72 + i * 0.001, -74.04 + i * 0.001) for i in range(30)]
    stations = pd.DataFrame(near + [("Far", 1, 40.76, -73.99)], columns=["station", "trips", "lat", "lng"])
    inside, left_out = visible_stations(stations)
    assert list(left_out["station"]) == ["Far"] and len(inside) == 30
    assert svg_map(stations).count("<circle") == 30
    assert "1 far-off stations with 1 trips" in map_note(stations)
    assert map_note(inside) == "Every station is drawn."
