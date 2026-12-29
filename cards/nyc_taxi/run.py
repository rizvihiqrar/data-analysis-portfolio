"""Build the taxi card: quality pass, three questions on three engines, answers, charts, timings."""
import os
import platform
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cards.nyc_taxi import engines
from common.db import ROOT

HERE = Path(__file__).parent
SQLITE_PATH = ROOT / "data" / "raw" / "taxi_clean.sqlite"


def normalise(rows):
    """Make rows from different engines comparable: tuples with floats rounded to 2 places."""
    return [tuple(round(v, 2) if isinstance(v, float) else v for v in row) for row in rows]


def analyse(parquet, zones_csv, sqlite_path=SQLITE_PATH, repeats=3):
    parquet = Path(parquet).as_posix()
    zones_csv = Path(zones_csv).as_posix()
    con, src_a, src_b, load_seconds = engines.duckdb_engines(parquet, zones_csv)
    out = {"quality": engines.quality(con, parquet), "duckdb_load_seconds": load_seconds}
    db, sqlite_load = engines.sqlite_engine(con, Path(sqlite_path), zones_csv)
    out["sqlite_load_seconds"] = sqlite_load
    out["answers"], timings = {}, []
    try:
        _run_questions(con, db, src_a, src_b, repeats, out, timings)
    finally:
        db.close()
    out["timings"] = pd.DataFrame(timings)
    out["agree"] = {q: all(rows_close(next(iter(res.values())), other) for other in res.values()) for q, res in out["answers"].items()}
    out["machine"] = f"{platform.system()} {platform.machine()}, {os.cpu_count()} logical processors, Python {platform.python_version()}"
    return out


def rows_close(a, b, tolerance=0.011):
    """Two answers agree when every cell matches; numbers may differ by a rounding step (engines round averages differently)."""
    if len(a) != len(b):
        return False
    for ra, rb in zip(a, b):
        if len(ra) != len(rb):
            return False
        for x, y in zip(ra, rb):
            if isinstance(x, float) or isinstance(y, float):
                if abs(x - y) > tolerance:
                    return False
            elif x != y:
                return False
    return True


def _run_questions(con, db, src_a, src_b, repeats, out, timings):
    for q in engines.QUESTIONS:
        results = {}
        for engine, label, run in (
            ("duckdb", "A DuckDB on the Parquet file", lambda: con.execute(engines.sql_for(q, "duckdb", src_a)).fetchall()),
            ("duckdb", "B DuckDB on a loaded table", lambda: con.execute(engines.sql_for(q, "duckdb", src_b)).fetchall()),
            ("sqlite", "C SQLite, plain table", lambda: db.execute(engines.sql_for(q, "sqlite", "clean_trips")).fetchall()),
        ):
            rows, median, _ = engines.timed(run, repeats)
            results[label] = normalise(rows)
            timings.append({"question": q, "engine": label, "median_seconds": round(median, 4)})
        out["answers"][q] = results


def write_results(r):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    r["quality"].to_csv(out / "quality_pass.csv", index=False)
    r["timings"].to_csv(out / "timings.csv", index=False)
    answers = {q: res["B DuckDB on a loaded table"] for q, res in r["answers"].items()}
    q1, q2, q3 = list(answers)
    pd.DataFrame(answers[q1], columns=["hour", "trips", "avg_total"]).to_csv(out / "q1_fare_by_hour.csv", index=False)
    pd.DataFrame(answers[q2], columns=["zone", "borough", "trips"]).to_csv(out / "q2_top_zones.csv", index=False)
    pd.DataFrame(answers[q3], columns=["band", "trips", "avg_tip_pct"]).to_csv(out / "q3_tip_by_distance.csv", index=False)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.plot([a[0] for a in answers[q1]], [a[2] for a in answers[q1]], marker="o", color="#b45309")
    ax.set_xlabel("Pickup hour")
    ax.set_ylabel("Average total fare ($)")
    ax.set_title("Average total fare by pickup hour")
    fig.tight_layout()
    fig.savefig(out / "q1_fare_by_hour.png", dpi=110)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    zones = answers[q2][::-1]
    ax.barh([z[0] for z in zones], [z[2] for z in zones], color="#1d4ed8")
    ax.set_title("Ten busiest pickup zones")
    ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(out / "q2_top_zones.png", dpi=110)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.bar([a[0][2:] for a in answers[q3]], [a[2] for a in answers[q3]], color="#0f766e")
    ax.set_ylabel("Average tip (% of fare)")
    ax.set_title("Card tips by trip distance")
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(out / "q3_tip_by_distance.png", dpi=110)
    plt.close(fig)
    t = r["timings"].pivot(index="question", columns="engine", values="median_seconds")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    t.plot.bar(ax=ax, color=["#1d4ed8", "#60a5fa", "#b91c1c"], rot=10)
    ax.set_ylabel("Seconds (median of 3)")
    ax.set_title("The same three questions on three engines")
    ax.legend(fontsize=7)
    ax.tick_params(axis="x", labelsize=7)
    fig.tight_layout()
    fig.savefig(out / "timings.png", dpi=110)
    plt.close(fig)
    q = dict(zip(r["quality"]["reason"], r["quality"]["rows"]))
    lines = [
        "# NYC taxi summary",
        "",
        f"- Rows: {int(sum(q.values())):,}; kept {q['kept']:,} after the quality pass",
        *[f"  - {reason}: {n:,}" for reason, n in q.items() if reason != "kept"],
        f"- Loading the cleaned rows: DuckDB {r['duckdb_load_seconds']:.2f} s, SQLite {r['sqlite_load_seconds']:.1f} s",
        f"- Machine: {r['machine']}",
        "",
        "| Question | " + " | ".join(t.columns) + " |",
        "|---|" + "---:|" * len(t.columns),
    ]
    for question, row in t.iterrows():
        lines.append(f"| {question} | " + " | ".join(f"{row[c]:.3f} s" for c in t.columns) + " |")
    lines += ["", "All three engines gave the same answers to every question: " + ("yes" if all(r["agree"].values()) else "NO"), ""]
    (out / "taxi_summary.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    from cards.nyc_taxi.fetch import fetch

    parquet, zones = fetch()
    r = analyse(parquet, zones)
    write_results(r)
    print(r["quality"].to_string(index=False))
    print(r["timings"].to_string(index=False))
    print("engines agree:", r["agree"])


if __name__ == "__main__":
    sys.exit(main())
