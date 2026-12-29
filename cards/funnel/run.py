"""Build the funnel card: dedupe events, find skipped steps, count each step strictly."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cards.funnel.generate import SEEDED, make_events
from common.db import connect, load, read_queries

HERE = Path(__file__).parent


def never_larger(counts):
    """The funnel rule: each step count is never larger than the step before it.
    Returns the (step number, count, previous count) pairs that break it."""
    return [(i + 1, c, counts[i - 1]) for i, c in enumerate(counts) if i > 0 and c > counts[i - 1]]


def analyse(events, sessions):
    con = connect()
    load(con, {"events": events, "sessions": sessions})
    q = read_queries(HERE / "funnel.sql")
    con.execute(q["dedupe"])
    con.execute(q["per_session"])
    out = {"events_before": len(events), "events_after": con.execute("select count(*) from events_clean").fetchone()[0]}
    out["skipped"] = con.execute(q["skipped_steps"]).fetchdf()
    out["naive"] = con.execute(q["naive"]).fetchdf()
    out["strict"] = con.execute(q["strict"]).fetchdf()
    out["by_device"] = con.execute(q["by_device"]).fetchdf()
    counts = out["strict"]["sessions"].tolist()
    out["strict_violations"] = never_larger(counts)
    out["step_rates"] = [None] + [round(counts[i] / counts[i - 1], 4) for i in range(1, len(counts))]
    out["overall_rate"] = round(counts[-1] / counts[0], 4)
    return out


def write_results(r):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    funnel = r["strict"].copy()
    funnel["step_conversion"] = r["step_rates"]
    funnel.to_csv(out / "funnel.csv", index=False)
    r["skipped"].to_csv(out / "skipped_steps.csv", index=False)
    dev = r["by_device"].copy()
    dev["conversion"] = (dev["purchased"] / dev["viewed"]).round(4)
    dev.to_csv(out / "by_device.csv", index=False)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.barh(funnel["step"][::-1], funnel["sessions"][::-1], color="#0f766e")
    for y, v in enumerate(funnel["sessions"][::-1]):
        ax.text(v, y, f" {v:,}", va="center", fontsize=8)
    ax.set_title("Sessions reaching each step")
    fig.tight_layout()
    fig.savefig(out / "funnel.png", dpi=110)
    plt.close(fig)
    naive = dict(zip(r["naive"]["step"], r["naive"]["sessions"]))
    strict = dict(zip(funnel["step"], funnel["sessions"]))
    lines = [
        "# Funnel summary",
        "",
        "Made-up events for a web shop, with seeded tracking faults.",
        "",
        f"- Events: {r['events_before']:,} before removing repeats, {r['events_after']:,} after",
        f"- Sessions showing a step without the step before it: {len(r['skipped'])}",
        f"- Purchases: {naive['purchase']} counted naively, {strict['purchase']} when a session must reach every earlier step",
        f"- Overall conversion, view to purchase: {r['overall_rate']:.2%}",
        f"- Step counts that break the never-larger rule after counting strictly: {len(r['strict_violations'])}",
        "",
        "| Step | Sessions | From the step before |",
        "|---|---:|---:|",
    ]
    for step, n, rate in zip(funnel["step"], funnel["sessions"], r["step_rates"]):
        lines.append(f"| {step} | {n:,} | {'' if rate is None else f'{rate:.1%}'} |")
    (out / "funnel_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    events, sessions = make_events()
    r = analyse(events, sessions)
    write_results(r)
    print(f"seeded: {SEEDED}; skipped sessions found: {len(r['skipped'])}; overall conversion {r['overall_rate']}")


if __name__ == "__main__":
    sys.exit(main())
