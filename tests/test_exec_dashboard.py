from decimal import Decimal
from pathlib import Path

import pandas as pd

from cards.exec_dashboard.build import compute, page
from cards.exec_dashboard.check import check, totals_from_csv
from cards.exec_dashboard.generate import make_sales

RESULTS = Path(__file__).resolve().parent.parent / "cards" / "exec_dashboard" / "results"


def three_rows():
    """Worked by hand: gross 1,000 + 500 + 250 = 1,750; discounts 50 + 0 + 25 = 75;
    cogs 400 + 200 + 100 = 700; net 1,675; profit 975; margin 975 / 1,675 = 0.5821."""
    return pd.DataFrame(
        [
            ("Government", "Canada", "Paseo", "Low", 10, 1000.0, 50.0, 400.0, "2024-01"),
            ("Government", "France", "Velo", "None", 5, 500.0, 0.0, 200.0, "2024-01"),
            ("Midmarket", "Canada", "Paseo", "Medium", 2, 250.0, 25.0, 100.0, "2024-02"),
        ],
        columns=["segment", "country", "product", "discount_band", "units", "gross_sales", "discounts", "cogs", "month"],
    )


def write(tmp_path, frame):
    csv_path = tmp_path / "sales.csv"
    html_path = tmp_path / "dashboard.html"
    frame.to_csv(csv_path, index=False)
    html_path.write_text(page(compute(frame)), encoding="utf-8")
    return csv_path, html_path


def test_kpis_by_hand():
    k = compute(three_rows())["kpis"]
    assert k["gross_sales"] == 1750.0
    assert k["discounts"] == 75.0
    assert k["net_sales"] == 1675.0
    assert k["profit"] == 975.0
    assert k["profit_margin"] == 0.5821


def test_breakdowns_by_hand():
    r = compute(three_rows())
    assert dict(zip(r["by_segment"]["segment"], r["by_segment"]["net_sales"])) == {"Government": 1450.0, "Midmarket": 225.0}
    assert dict(zip(r["by_month"]["month"], r["by_month"]["net_sales"])) == {"2024-01": 1450.0, "2024-02": 225.0}
    assert dict(zip(r["by_country"]["country"], r["by_country"]["profit"])) == {"Canada": 675.0, "France": 300.0}


def test_page_matches_the_source_file(tmp_path):
    rows = check(*write(tmp_path, three_rows()))
    assert rows and all(ok for *_, ok in rows)


def test_page_matches_on_the_full_sample(tmp_path):
    rows = check(*write(tmp_path, make_sales()))
    assert len(rows) == 5 + 5 + 12 + 5 + 1
    assert all(ok for *_, ok in rows)


def test_check_catches_a_wrong_kpi(tmp_path):
    csv_path, html_path = write(tmp_path, three_rows())
    text = html_path.read_text(encoding="utf-8").replace('data-kpi="net_sales" data-value="1675.0000"', 'data-kpi="net_sales" data-value="1750.0000"')
    html_path.write_text(text, encoding="utf-8")
    bad = [what for what, _, _, ok in check(csv_path, html_path) if not ok]
    assert "net_sales" in bad


def test_check_catches_a_wrong_bar_and_a_missing_bar(tmp_path):
    csv_path, html_path = write(tmp_path, three_rows())
    text = html_path.read_text(encoding="utf-8")
    text = text.replace('data-label="Midmarket" data-value="225.00"', 'data-label="Midmarket" data-value="999.00"')
    html_path.write_text(text, encoding="utf-8")
    bad = [what for what, _, _, ok in check(csv_path, html_path) if not ok]
    assert "Net Sales By Segment: Midmarket" in bad
    assert "segment bars add up to net sales" in bad


def test_source_totals_use_exact_decimals(tmp_path):
    # 0.1 + 0.2 style trouble: three rows of 0.10 must total exactly 0.30
    frame = pd.concat([three_rows().iloc[:1].assign(gross_sales=0.10, discounts=0.0, cogs=0.0)] * 3)
    path = tmp_path / "decimals.csv"
    frame.to_csv(path, index=False)
    kpis, _ = totals_from_csv(path)
    assert kpis["gross_sales"] == Decimal("0.30")


def test_a_loss_making_country_still_gets_a_visible_bar_and_a_match(tmp_path):
    frame = three_rows().copy()
    frame.loc[1, ["gross_sales", "discounts", "cogs"]] = [100.0, 0.0, 900.0]  # France loses 800
    csv_path, html_path = write(tmp_path, frame)
    text = html_path.read_text(encoding="utf-8")
    assert "width:-" not in text and 'class="bar neg"' in text
    assert all(ok for *_, ok in check(csv_path, html_path))


def test_every_kpi_has_a_one_line_meaning():
    text = (RESULTS / "kpi_definitions.md").read_text(encoding="utf-8")
    assert text.count("- **") == 5
    assert all(len(line) < 140 for line in text.splitlines())


def test_committed_dashboard_still_matches_its_source():
    assert all(ok for *_, ok in check(RESULTS / "financial_sample.csv", RESULTS / "dashboard.html"))
