"""Build the executive dashboard page from the sales table, using SQL for every figure."""
import html
import sys
from pathlib import Path

from cards.exec_dashboard.generate import make_sales
from common.db import connect, load, read_queries

HERE = Path(__file__).parent
KPI_DEFINITIONS = [
    ("gross_sales", "Gross Sales", "money", "Units sold times the list price, before any discount."),
    ("discounts", "Discounts", "money", "Money given back as discounts on those sales."),
    ("net_sales", "Net Sales", "money", "Gross sales minus discounts: what customers actually paid."),
    ("profit", "Profit", "money", "Net sales minus the cost of making the goods."),
    ("profit_margin", "Profit Margin", "percent", "Profit divided by net sales."),
]


def compute(sales):
    con = connect()
    load(con, {"sales": sales})
    q = read_queries(HERE / "kpis.sql")
    return {
        "kpis": con.execute(q["kpis"]).fetchdf().iloc[0].to_dict(),
        "by_segment": con.execute(q["by_segment"]).fetchdf(),
        "by_month": con.execute(q["by_month"]).fetchdf(),
        "by_country": con.execute(q["by_country"]).fetchdf(),
    }


def fmt(kind, value):
    return f"{value * 100:.1f}%" if kind == "percent" else f"${value:,.2f}"


def bars(frame, label_col, value_col, title):
    top = float(frame[value_col].abs().max())
    rows = []
    for i, row in enumerate(frame.itertuples(index=False)):
        label, value = getattr(row, label_col), float(getattr(row, value_col))
        width = 100 * abs(value) / top if top else 0
        sign = "-" if value < 0 else ""
        rows.append(
            f'<li><span class="label">{html.escape(str(label))}</span>'
            f'<span class="bar{" neg" if value < 0 else ""}" style="width:{width:.1f}%" role="img" aria-label="{html.escape(str(label))} {sign}${abs(value):,.2f}{" (a loss)" if value < 0 else ""}"></span>'
            f'<span class="num" data-chart="{html.escape(title)}" data-label="{html.escape(str(label))}" data-value="{value:.2f}">{sign}${abs(value):,.0f}</span></li>'
        )
    return f'<section><h2>{html.escape(title)}</h2><ul class="chart">{"".join(rows)}</ul></section>'


def page(r):
    tiles = []
    for key, label, kind, meaning in KPI_DEFINITIONS:
        value = float(r["kpis"][key])
        tiles.append(
            f'<div class="tile"><h3>{label}</h3><p class="big" data-kpi="{key}" data-value="{value:.4f}">{fmt(kind, value)}</p><p class="def">{meaning}</p></div>'
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Executive Sales Dashboard</title>
<style>
:root{{--bg:#f8fafc;--fg:#0f172a;--card:#fff;--line:#cbd5e1;--bar:#1d4ed8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b1220;--fg:#e2e8f0;--card:#111a2e;--line:#334155;--bar:#60a5fa}}}}
body{{font-family:Roboto,Arial,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:24px;max-width:960px;margin-inline:auto}}
h1{{margin-top:0}} .tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
.tile,section{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}}
.big{{font-size:1.6rem;font-weight:700;margin:4px 0}} .def{{font-size:.85rem;margin:0}}
ul.chart{{list-style:none;padding:0;margin:0}} ul.chart li{{display:grid;grid-template-columns:130px 1fr 90px;gap:8px;align-items:center;min-height:32px}}
.bar{{display:block;height:14px;background:var(--bar);border-radius:3px}} .bar.neg{{background:repeating-linear-gradient(45deg,var(--bar),var(--bar) 4px,transparent 4px,transparent 8px);border:1px solid var(--bar)}} .num{{text-align:right;font-variant-numeric:tabular-nums}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-top:12px}}
@media (prefers-reduced-motion:reduce){{*{{transition:none!important}}}}
</style></head><body>
<h1>Executive Sales Dashboard</h1>
<p>Made-up sales for one year. Every figure is computed in SQL from <code>financial_sample.csv</code> and checked against it by <code>check.py</code>. AI-drafted.</p>
<div class="tiles">{"".join(tiles)}</div>
<div class="grid">{bars(r["by_segment"], "segment", "net_sales", "Net Sales By Segment")}{bars(r["by_month"], "month", "net_sales", "Net Sales By Month")}{bars(r["by_country"], "country", "profit", "Profit By Country")}</div>
</body></html>
"""


def main():
    sales = make_sales()
    sales.to_csv(HERE / "results" / "financial_sample.csv", index=False)
    r = compute(sales)
    (HERE / "results" / "dashboard.html").write_text(page(r), encoding="utf-8")
    definitions = ["# Five KPIs", ""] + [f"- **{label}**: {meaning}" for _, label, _, meaning in KPI_DEFINITIONS]
    (HERE / "results" / "kpi_definitions.md").write_text("\n".join(definitions) + "\n", encoding="utf-8")
    print({k: float(v) for k, v in r["kpis"].items()})


if __name__ == "__main__":
    sys.exit(main())
