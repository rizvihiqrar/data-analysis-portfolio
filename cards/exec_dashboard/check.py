"""Check the dashboard page against the source file, without using SQL or pandas.

The page's figures are read back out of the HTML (data-kpi and data-chart attributes) and compared
with sums worked out again from the CSV using exact decimal arithmetic. Exit code 1 means a mismatch.
"""
import csv
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
CENT = Decimal("0.01")


def totals_from_csv(path):
    gross = disc = cogs = Decimal(0)
    seg, month, country = {}, {}, {}
    with Path(path).open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            g, d, c = Decimal(row["gross_sales"]), Decimal(row["discounts"]), Decimal(row["cogs"])
            gross, disc, cogs = gross + g, disc + d, cogs + c
            net = g - d
            seg[row["segment"]] = seg.get(row["segment"], Decimal(0)) + net
            month[row["month"]] = month.get(row["month"], Decimal(0)) + net
            country[row["country"]] = country.get(row["country"], Decimal(0)) + (net - c)
    net_total = gross - disc
    profit = net_total - cogs
    kpis = {
        "gross_sales": gross,
        "discounts": disc,
        "net_sales": net_total,
        "profit": profit,
        "profit_margin": (profit / net_total) if net_total else Decimal(0),
    }
    charts = {"Net Sales By Segment": seg, "Net Sales By Month": month, "Profit By Country": country}
    return kpis, charts


def figures_from_page(path):
    text = Path(path).read_text(encoding="utf-8")
    kpis = {k: Decimal(v) for k, v in re.findall(r'data-kpi="(\w+)" data-value="([-\d.]+)"', text)}
    charts = {}
    for title, label, value in re.findall(r'data-chart="([^"]+)" data-label="([^"]+)" data-value="([-\d.]+)"', text):
        charts.setdefault(title, {})[label] = Decimal(value)
    return kpis, charts


def check(csv_path, html_path):
    """Return a list of (what, page value, source value, ok) rows."""
    src_kpis, src_charts = totals_from_csv(csv_path)
    page_kpis, page_charts = figures_from_page(html_path)
    rows = []
    for key, source in src_kpis.items():
        shown = page_kpis.get(key)
        tolerance = Decimal("0.00005") if key == "profit_margin" else Decimal("0.005")
        ok = shown is not None and abs(shown - source) <= tolerance
        rows.append((key, shown, source.quantize(Decimal("0.0001")), ok))
    for title, source in src_charts.items():
        shown_chart = page_charts.get(title, {})
        for label, value in sorted(source.items()):
            shown = shown_chart.get(label)
            ok = shown is not None and abs(shown - value.quantize(CENT, ROUND_HALF_UP)) <= Decimal("0.005")
            rows.append((f"{title}: {label}", shown, value.quantize(CENT), ok))
        extra = set(shown_chart) - set(source)
        for label in sorted(extra):
            rows.append((f"{title}: {label}", shown_chart[label], None, False))
    # the segment bars must also add up to net sales
    seg_total = sum(page_charts.get("Net Sales By Segment", {}).values(), Decimal(0))
    net = page_kpis.get("net_sales", Decimal(0))
    rows.append(("segment bars add up to net sales", seg_total, net, abs(seg_total - net) <= Decimal("0.05")))
    return rows


def main():
    rows = check(RESULTS / "financial_sample.csv", RESULTS / "dashboard.html")
    with (RESULTS / "dashboard_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["figure", "on the page", "from the source file", "match"])
        for what, shown, source, ok in rows:
            w.writerow([what, shown, source, "yes" if ok else "NO"])
    bad = [r for r in rows if not r[3]]
    print(f"{len(rows)} figures checked, {len(bad)} do not match")
    for what, shown, source, _ in bad:
        print(f"  {what}: page {shown}, source {source}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
