"""Build the Citi Bike card: quality pass, KPIs, a station map and a daily operations page."""
import html
import sys
from pathlib import Path

import pandas as pd

from common.db import connect, read_queries, sql_path

HERE = Path(__file__).parent


def load_raw(con, source):
    if isinstance(source, pd.DataFrame):
        con.register("_raw", source.where(source.notna(), "").astype(str))
        con.execute("create or replace table raw as select * from _raw")
    else:
        con.execute(f"create or replace table raw as select * from read_csv('{sql_path(source)}', header = true, all_varchar = true)")


def analyse(source):
    con = connect()
    load_raw(con, source)
    q = read_queries(HERE / "trips.sql")
    con.execute(q["typed"])
    con.execute(q["reasons"])
    out = {"rows": con.execute("select count(*) from raw").fetchone()[0]}
    out["quality"] = con.execute(q["quality"]).fetchdf()
    con.execute(q["clean"])
    out["kpis"] = con.execute(q["kpis"]).fetchdf().iloc[0].to_dict()
    for name in ("by_hour", "by_day", "top_stations", "stations", "by_rider"):
        out[name] = con.execute(q[name]).fetchdf()
    return out


def busiest_hour(r):
    row = r["by_hour"].sort_values(["trips", "hour"], ascending=[False, True]).iloc[0]
    return int(row["hour"]), int(row["trips"])


def hour_label(h):
    return f"{h % 12 or 12} {'a.m.' if h < 12 else 'p.m.'}"


def visible_stations(stations):
    """Stations inside the main cluster. A few far-off stations would squash everything else into a corner,
    so the box is the 5th to 95th percentile of positions, widened by a tenth of its size."""
    box = {}
    for col in ("lat", "lng"):
        lo, hi = stations[col].quantile(0.05), stations[col].quantile(0.95)
        pad = (hi - lo) * 0.1
        box[col] = (lo - pad, hi + pad)
    inside = stations["lat"].between(*box["lat"]) & stations["lng"].between(*box["lng"])
    return stations[inside], stations[~inside]


def svg_map(stations, size=520):
    """A plain scatter of station positions; the size of a dot is the trips started there."""
    stations, _ = visible_stations(stations)
    pad = 24
    lat_min, lat_max = stations["lat"].min(), stations["lat"].max()
    lng_min, lng_max = stations["lng"].min(), stations["lng"].max()
    span = max(lat_max - lat_min, (lng_max - lng_min) * 0.76, 1e-6)  # about 0.76 of a degree of latitude per degree of longitude at 40.7 N
    top = stations["trips"].max()
    dots = []
    for s in stations.itertuples(index=False):
        x = pad + (s.lng - lng_min) * 0.76 / span * (size - 2 * pad)
        y = size - pad - (s.lat - lat_min) / span * (size - 2 * pad)
        radius = 2 + 9 * (s.trips / top) ** 0.5
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="var(--bar)" fill-opacity="0.55" stroke="var(--bar)">'
            f"<title>{html.escape(s.station)}: {s.trips:,} trips</title></circle>"
        )
    return f'<svg viewBox="0 0 {size} {size}" role="img" aria-label="Map of {len(stations)} stations; bigger dots started more trips" width="100%">{"".join(dots)}</svg>'


def map_note(stations):
    _, left_out = visible_stations(stations)
    if left_out.empty:
        return "Every station is drawn."
    return f"{len(left_out)} far-off stations with {int(left_out['trips'].sum()):,} trips in all are left off the map so the main cluster stays readable."


def page(r):
    k = r["kpis"]
    hour, hour_trips = busiest_hour(r)
    max_hour = r["by_hour"]["trips"].max()
    hours = "".join(
        f'<li><span class="label">{hour_label(int(h))}</span><span class="bar" style="width:{100 * t / max_hour:.1f}%"></span>'
        f'<span class="num" data-chart="Trips By Hour" data-label="{int(h)}" data-value="{int(t)}">{int(t):,}</span></li>'
        for h, t in zip(r["by_hour"]["hour"], r["by_hour"]["trips"])
    )
    max_day = r["by_day"]["trips"].max()
    days = "".join(
        f'<li><span class="label">{pd.Timestamp(d).strftime("%b %d")}</span><span class="bar" style="width:{100 * t / max_day:.1f}%"></span>'
        f'<span class="num" data-chart="Trips By Day" data-label="{pd.Timestamp(d).strftime("%Y-%m-%d")}" data-value="{int(t)}">{int(t):,}</span></li>'
        for d, t in zip(r["by_day"]["day"], r["by_day"]["trips"])
    )
    top_rows = "".join(
        f'<tr><th scope="row">{html.escape(s.station)}</th><td class="num" data-chart="Top Stations" data-label="{html.escape(s.station)}" data-value="{s.trips}">{s.trips:,}</td></tr>'
        for s in r["top_stations"].itertuples(index=False)
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Citi Bike Daily Operations, Jersey City, January 2024</title>
<style>
:root{{--bg:#f8fafc;--fg:#0f172a;--card:#fff;--line:#cbd5e1;--bar:#0f766e}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b1220;--fg:#e2e8f0;--card:#111a2e;--line:#334155;--bar:#5eead4}}}}
body{{font-family:Roboto,Arial,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:24px;max-width:1000px;margin-inline:auto}}
.tiles,.grid{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}} .grid{{grid-template-columns:repeat(auto-fit,minmax(320px,1fr));margin-top:12px}}
.tile,section{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}}
.big{{font-size:1.6rem;font-weight:700;margin:4px 0}} h1{{margin-top:0}} h3{{margin:0}}
ul.chart{{list-style:none;padding:0;margin:0}} ul.chart li{{display:grid;grid-template-columns:62px 1fr 56px;gap:8px;align-items:center;min-height:24px;font-size:.85rem}}
.bar{{display:block;height:12px;background:var(--bar);border-radius:3px}} .num{{text-align:right;font-variant-numeric:tabular-nums}}
table{{width:100%;border-collapse:collapse}} th,td{{text-align:left;padding:6px;border-bottom:1px solid var(--line)}} td{{text-align:right}}
</style></head><body>
<h1>Citi Bike Daily Operations: Jersey City, January 2024</h1>
<p>Real trip records from the public Citi Bike system data. Every figure is computed in SQL and checked against the source file by <code>check.py</code>. AI-drafted.</p>
<div class="tiles">
<div class="tile"><h3>Trips</h3><p class="big" data-kpi="trips" data-value="{int(k['trips'])}">{int(k['trips']):,}</p></div>
<div class="tile"><h3>Median Trip</h3><p class="big" data-kpi="median_minutes" data-value="{k['median_minutes']}">{k['median_minutes']} min</p></div>
<div class="tile"><h3>Stations Used</h3><p class="big" data-kpi="start_stations" data-value="{int(k['start_stations'])}">{int(k['start_stations'])}</p></div>
<div class="tile"><h3>Busiest Hour</h3><p class="big" data-kpi="busiest_hour" data-value="{hour}">{hour_label(hour)}</p><p>{hour_trips:,} trips started then</p></div>
</div>
<div class="grid">
<section><h2>Where Trips Start</h2>{svg_map(r["stations"])}<p>Each dot is a station; a bigger dot means more trips started there. {map_note(r["stations"])}</p></section>
<section><h2>Ten Busiest Stations</h2><table><thead><tr><th scope="col">Station</th><th scope="col">Trips</th></tr></thead><tbody>{top_rows}</tbody></table></section>
<section><h2>Trips By Hour</h2><ul class="chart">{hours}</ul></section>
<section><h2>Trips By Day</h2><ul class="chart">{days}</ul></section>
</div>
<section style="margin-top:12px"><h2>About The Data</h2><p>Source: Citi Bike System Data (Jersey City, January 2024), shared under the Citi Bike Data License Agreement. It holds no rider names or accounts, and nothing here tries to identify a rider. The raw trip file is not republished; this page holds summary figures only.</p></section>
</body></html>
"""


def write_results(r):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    r["quality"].to_csv(out / "quality_pass.csv", index=False)
    r["by_hour"].to_csv(out / "trips_by_hour.csv", index=False)
    r["by_day"].to_csv(out / "trips_by_day.csv", index=False)
    r["top_stations"].to_csv(out / "top_stations.csv", index=False)
    r["by_rider"].to_csv(out / "by_rider_type.csv", index=False)
    (out / "operations.html").write_text(page(r), encoding="utf-8")
    hour, trips = busiest_hour(r)
    q = dict(zip(r["quality"]["reason"], r["quality"]["rows"]))
    k = r["kpis"]
    lines = [
        "# Citi Bike operations summary",
        "",
        f"- Rows: {r['rows']:,}; kept {q.get('kept', 0):,} after the quality pass",
        *[f"  - {reason}: {n:,}" for reason, n in q.items() if reason != "kept"],
        f"- Trips: {int(k['trips']):,} from {int(k['start_stations'])} stations; median trip {k['median_minutes']} minutes",
        f"- Busiest hour: {hour_label(hour)} ({trips:,} trips)",
        f"- Busiest station: {r['top_stations'].iloc[0]['station']} ({int(r['top_stations'].iloc[0]['trips']):,} trips)",
        "",
    ]
    (out / "operations_summary.md").write_text("\n".join(lines), encoding="utf-8")


def main(path=None):
    from cards.citibike.fetch import fetch

    r = analyse(path or fetch())
    write_results(r)
    print(r["quality"].to_string(index=False))
    print(r["kpis"], busiest_hour(r))


if __name__ == "__main__":
    sys.exit(main())
