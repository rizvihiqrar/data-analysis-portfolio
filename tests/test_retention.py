from pathlib import Path

import pandas as pd
import pytest

from cards.retention.run import analyse, drop_first_cohort

COLUMNS = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]
RESULTS = Path(__file__).resolve().parent.parent / "cards" / "retention" / "results"


def hand_made():
    rows = [
        # kept rows: A buys in January and March, B in January only, C in February and March
        ("1001", "S1", "pen", 2, "2011-01-05 10:00:00", 10.0, "A", "United Kingdom"),
        ("1002", "S1", "pen", 3, "2011-01-07 11:00:00", 4.0, "B", "France"),
        ("1003", "S2", "mug", 1, "2011-02-03 12:00:00", 7.0, "C", "United Kingdom"),
        ("1004", "S2", "mug", 1, "2011-03-10 13:00:00", 5.0, "A", "United Kingdom"),
        ("1005", "S3", "bag", 2, "2011-03-31 14:00:00", 3.0, "C", "United Kingdom"),
        # dirty rows, one of each kind
        ("C1006", "S1", "pen", -2, "2011-02-01 09:00:00", 10.0, "A", "United Kingdom"),  # cancelled
        ("1007", "S1", "pen", 1, "2011-02-02 09:00:00", 10.0, None, "United Kingdom"),  # no customer
        ("1002", "S1", "pen", 3, "2011-01-07 11:00:00", 4.0, "B", "France"),  # repeat of row 2
        ("1008", "S1", "pen", -1, "2011-02-04 09:00:00", 10.0, "B", "France"),  # negative quantity
        ("1009", "S1", "pen", 1, "2011-02-05 09:00:00", 0.0, "B", "France"),  # zero price
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


@pytest.fixture(scope="module")
def result():
    return analyse(hand_made())


def test_quality_pass_counts_each_kind_once(result):
    q = dict(zip(result["quality"]["reason"], result["quality"]["rows"]))
    assert q == {
        "kept": 5,
        "cancelled order": 1,
        "missing customer id": 1,
        "repeated row": 1,
        "bad quantity or price": 2,
    }
    assert sum(q.values()) == result["rows"] == 10


def test_cohort_sizes_and_retention_by_hand(result):
    sizes = dict(zip(pd.to_datetime(result["cohort_sizes"]["cohort"]).dt.strftime("%Y-%m"), result["cohort_sizes"]["customers"]))
    assert sizes == {"2011-02": 1}
    full = analyse(hand_made(), skip_first_cohort=False)
    assert dict(zip(pd.to_datetime(full["cohort_sizes"]["cohort"]).dt.strftime("%Y-%m"), full["cohort_sizes"]["customers"])) == {"2011-01": 2, "2011-02": 1}
    assert result["matrix"].loc["2011-02"].equals(full["matrix"].loc["2011-02"])
    m = full["matrix"]
    assert m.loc["2011-01", 0] == 1.0
    assert m.loc["2011-01", 1] == 0.0  # nobody from January bought in February
    assert m.loc["2011-01", 2] == 0.5  # A came back in March
    assert m.loc["2011-02", 1] == 1.0  # C came back in March
    assert pd.isna(m.loc["2011-02", 2])  # April is not in the data yet


def test_average_retention_only_uses_cohorts_that_can_be_seen():
    r = analyse(hand_made(), skip_first_cohort=False)
    assert r["average"][1] == pytest.approx(1 / 3, abs=1e-4)  # (0 * 2 + 1 * 1) / 3
    assert r["average"][2] == 0.5  # only the January cohort is old enough
    assert 3 not in r["average"]


def test_the_first_month_is_left_out_of_the_matrix_and_averages_by_default(result):
    # January holds everyone who was already a customer, so only the February cohort counts
    assert result["average"] == {1: 1.0}
    assert list(result["matrix"].index) == ["2011-02"]
    assert list(pd.to_datetime(result["cohort_sizes"]["cohort"]).dt.strftime("%Y-%m")) == ["2011-02"]
    assert result["customers"] == 3  # everyone is still counted as a customer


def test_a_month_is_partial_unless_the_data_reaches_its_last_day():
    rows = hand_made()
    rows = rows[rows["InvoiceDate"] < "2011-03-31"]  # the data now stops on 10 March
    r = analyse(rows, skip_first_cohort=False)
    assert r["last_full_month"] == "2011-02"
    assert r["matrix"].loc["2011-01", 1] == 0.0
    assert pd.isna(r["matrix"].loc["2011-01", 2])  # March is not finished


def test_words_like_none_and_nan_are_not_treated_as_missing():
    frame = pd.DataFrame([("1", "S", "None", 1, "2011-01-05 10:00:00", 1.0, "nan", "UK")], columns=COLUMNS)
    q = dict(zip(analyse(frame)["quality"]["reason"], analyse(frame)["quality"]["rows"]))
    assert q == {"kept": 1}


def test_segments_and_totals_by_hand(result):
    freq = result["frequency"].set_index("segment")
    assert freq.loc["1 one-time (1 order)", "customers"] == 1  # B
    assert freq.loc["2 repeat (2 to 4 orders)", "customers"] == 2  # A and C
    assert result["customers"] == 3
    assert result["revenue"] == 2 * 10.0 + 3 * 4.0 + 7.0 + 5.0 + 2 * 3.0  # 50.0
    assert freq["revenue"].sum() == result["revenue"]
    country = result["country"].set_index("region")
    assert country.loc["Other countries", "customers"] == 1


def test_committed_real_run_is_consistent():
    quality = pd.read_csv(RESULTS / "quality_pass.csv").set_index("reason")["rows"]
    assert quality.sum() == 541_909  # every row of the public file got exactly one reason
    assert quality["kept"] == 392_692
    sizes = pd.read_csv(RESULTS / "cohort_sizes.csv")
    assert "2010-12-01" not in set(sizes["cohort"])
    assert sizes["customers"].sum() == 4_338 - 885  # everyone except the December 2010 group
    assert "2010-12" not in set(pd.read_csv(RESULTS / "cohort_retention.csv", index_col=0).index)
    assert "December 2010 is left out" in (RESULTS / "retention_summary.md").read_text(encoding="utf-8")
    segments = pd.read_csv(RESULTS / "segments_by_orders.csv")
    assert segments["customers"].sum() == 4_338


def test_drop_first_cohort_works_by_date_not_position():
    sizes = pd.DataFrame({"cohort": ["2011-03-01", "2010-12-01", "2011-01-01"], "customers": [3, 9, 5]})
    kept, dropped = drop_first_cohort(sizes)
    assert dropped == "December 2010"
    assert dict(zip(kept["cohort"], kept["customers"])) == {"2011-03-01": 3, "2011-01-01": 5}


def test_drop_first_cohort_handles_one_row_and_empty_frames():
    one = pd.DataFrame({"cohort": ["2011-01-01"], "customers": [4]})
    kept, dropped = drop_first_cohort(one)
    assert kept.empty and dropped == "January 2011"
    kept, dropped = drop_first_cohort(one.iloc[0:0])
    assert kept.empty and dropped is None


def test_summary_names_the_dropped_month_only_when_one_is_dropped(tmp_path, monkeypatch):
    from cards.retention import run as mod

    results = [(analyse(hand_made(), skip_first_cohort=skip), expected) for skip, expected in ((True, True), (False, False))]
    for r, expected in results:
        monkeypatch.setattr(mod, "HERE", tmp_path)
        mod.write_results(r)
        text = (tmp_path / "results" / "retention_summary.md").read_text(encoding="utf-8")
        assert ("January 2011 is left out" in text) is expected
