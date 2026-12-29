"""Build the retention card: quality pass, monthly cohorts, retention matrix, segments."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common.db import connect, read_queries, sql_path

HERE = Path(__file__).parent
MAX_K = 12
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]  # fixed names, so the text does not depend on the locale


def load_raw(con, source):
    if isinstance(source, pd.DataFrame):
        con.register("_raw", source.where(source.notna(), "").astype(str))
        con.execute("create or replace table raw as select * from _raw")
    else:
        con.execute(f"create or replace table raw as select * from read_csv('{sql_path(source)}', header = true, all_varchar = true)")


def drop_first_cohort(sizes):
    """Remove the earliest cohort by date (not by position); returns the remaining frame and the dropped month."""
    if sizes.empty:
        return sizes, None
    dates = pd.to_datetime(sizes["cohort"])
    first = dates.min()
    return sizes[dates != first].reset_index(drop=True), f"{MONTHS[first.month - 1]} {first.year}"


def analyse(source, skip_first_cohort=True):
    """`skip_first_cohort`: the first month of the file holds everyone who was already a customer, not new
    customers mixed with new ones, so that month is left out of the matrix, the chart and the averages.
    The customer total still counts everyone, and those customers are not mistaken for new ones later."""
    con = connect()
    load_raw(con, source)
    quality_sql = HERE / "quality.sql"
    queries = read_queries(quality_sql)
    for name in ("typed", "reasons"):
        con.execute(queries[name])
    out = {"rows": con.execute("select count(*) from raw").fetchone()[0]}
    out["quality"] = con.execute(queries["quality"]).fetchdf()
    con.execute(queries["clean"])
    cohort_queries = read_queries(HERE / "cohorts.sql")
    for name in ("active", "first_month", "retention"):
        con.execute(cohort_queries[name])
    sizes = con.execute(cohort_queries["cohort_sizes"]).fetchdf()
    out["customers"] = int(sizes["customers"].sum())
    out["dropped_cohort"] = None
    if skip_first_cohort:
        sizes, dropped = drop_first_cohort(sizes)
        out["dropped_cohort"] = dropped
    out["cohort_sizes"] = sizes
    last = con.execute("select max(ts) from clean").fetchone()[0]
    # the last month is partial unless the data runs to its end
    last_full = pd.Timestamp(last).to_period("M") if pd.Timestamp(last).is_month_end else pd.Timestamp(last).to_period("M") - 1
    ret = con.execute("select cohort, k, active from retention").fetchdf()
    ret["cohort"] = pd.to_datetime(ret["cohort"])
    size_map = dict(zip(pd.to_datetime(sizes["cohort"]), sizes["customers"]))
    cohorts = sorted(size_map)
    matrix = pd.DataFrame(np.nan, index=[c.strftime("%Y-%m") for c in cohorts], columns=range(MAX_K + 1))
    for c in cohorts:
        for k in range(MAX_K + 1):
            if c.to_period("M") + k <= last_full:
                matrix.loc[c.strftime("%Y-%m"), k] = 0.0
    for row in ret.itertuples():
        if row.cohort in size_map and row.k <= MAX_K and not np.isnan(matrix.loc[row.cohort.strftime("%Y-%m"), row.k]):
            matrix.loc[row.cohort.strftime("%Y-%m"), row.k] = row.active / size_map[row.cohort]
    out["matrix"] = matrix.round(4)
    out["last_full_month"] = str(last_full)
    # weighted average retention at month k over the cohorts that can be observed that far
    avg = {}
    for k in range(1, MAX_K + 1):
        cols = [c for c in cohorts if c.to_period("M") + k <= last_full]
        if cols:
            active = sum(matrix.loc[c.strftime("%Y-%m"), k] * size_map[c] for c in cols)
            avg[k] = round(float(active / sum(size_map[c] for c in cols)), 4)
    out["average"] = avg
    out["frequency"] = con.execute(cohort_queries["frequency_segments"]).fetchdf()
    out["country"] = con.execute(cohort_queries["country_segments"]).fetchdf()
    out["revenue"] = round(float(con.execute("select sum(amount) from clean").fetchone()[0]), 2)
    return out


def write_results(r):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    r["quality"].to_csv(out / "quality_pass.csv", index=False)
    r["matrix"].to_csv(out / "cohort_retention.csv")
    r["cohort_sizes"].to_csv(out / "cohort_sizes.csv", index=False)
    r["frequency"].to_csv(out / "segments_by_orders.csv", index=False)
    r["country"].to_csv(out / "segments_by_country.csv", index=False)
    m = r["matrix"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    shown = ax.imshow(m.to_numpy(dtype=float) * 100, cmap="Blues", vmin=0, vmax=60, aspect="auto")
    ax.set_xticks(range(MAX_K + 1))
    ax.set_yticks(range(len(m)))
    ax.set_yticklabels(m.index, fontsize=7)
    ax.set_xlabel("Months since first purchase")
    ax.set_title("Share of each monthly cohort still buying (%)")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m.iloc[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center", fontsize=6, color="white" if v > 0.35 else "#0f172a")
    fig.colorbar(shown, ax=ax, label="%")
    fig.tight_layout()
    fig.savefig(out / "cohort_retention.png", dpi=110)
    plt.close(fig)
    q = dict(zip(r["quality"]["reason"], r["quality"]["rows"]))
    removed = r["rows"] - q.get("kept", 0)
    freq = r["frequency"].set_index("segment")
    lines = [
        "# Customer retention summary",
        "",
        "Public Online Retail transactions (UC Irvine, CC BY 4.0): a UK gift shop, December 2010 to December 2011.",
        "",
        f"- Rows: {r['rows']:,}; removed {removed:,} ({removed / r['rows']:.1%}) in the quality pass, kept {q.get('kept', 0):,}",
    ]
    for reason, n in q.items():
        if reason != "kept":
            lines.append(f"  - {reason}: {n:,}")
    lines += [
        f"- Customers: {r['customers']:,}; revenue kept: £{r['revenue']:,.2f}",
        "- Retention (average over new-customer cohorts that can be seen that far"
        + (f"; {r['dropped_cohort']} is left out because that cohort mixes customers who already existed with new ones, and the file cannot tell them apart" if r["dropped_cohort"] else "")
        + f"; last full month {r['last_full_month']}): "
        + ", ".join(f"month {k}: {v:.1%}" for k, v in r["average"].items() if k in (1, 3, 6, 12)),
        "",
        "| Segment | Customers | Revenue (£) |",
        "|---|---:|---:|",
    ]
    for seg, row in freq.iterrows():
        lines.append(f"| {seg[2:]} | {int(row['customers']):,} | {row['revenue']:,.2f} |")
    (out / "retention_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(path=None):
    from cards.retention.fetch import fetch

    r = analyse(path or fetch())
    write_results(r)
    print(r["quality"].to_string(index=False))
    print("customers", r["customers"], "average retention", r["average"])


if __name__ == "__main__":
    sys.exit(main())
