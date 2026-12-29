"""Build the A/B card: clean the experiment table, compare 1-day and 7-day retention."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cards.ab_test.generate import SEEDED, make_experiment
from cards.ab_test.stats import recommend, sample_ratio_check, sample_size_per_group, two_proportion_z
from common.db import connect, load

HERE = Path(__file__).parent
OUTLIER_ROUNDS = 10_000  # nobody plays this many rounds in the first two weeks


def analyse(frame):
    con = connect()
    load(con, {"raw": frame})
    out = {"rows_before": len(frame)}
    con.execute(
        f"""create or replace table clean as
            select * from raw
            where sum_gamerounds < {OUTLIER_ROUNDS}
            qualify row_number() over (partition by userid order by sum_gamerounds desc) = 1"""
    )
    out["rows_after"] = con.execute("select count(*) from clean").fetchone()[0]
    out["outliers_removed"] = con.execute(f"select count(*) from raw where sum_gamerounds >= {OUTLIER_ROUNDS}").fetchone()[0]
    groups = con.execute(
        """select version, count(*) as users,
                  sum(retention_1::int) as day1, sum(retention_7::int) as day7,
                  median(sum_gamerounds) as median_rounds
           from clean group by 1 order by 1"""
    ).fetchdf()
    out["groups"] = groups
    a, b = groups.iloc[0], groups.iloc[1]  # gate_30 is the current version, gate_40 the change
    out["day1"] = two_proportion_z(int(a.day1), int(a.users), int(b.day1), int(b.users))
    out["day7"] = two_proportion_z(int(a.day7), int(a.users), int(b.day7), int(b.users))
    out["split"] = sample_ratio_check(int(a.users), int(b.users))
    out["needed_per_group"] = sample_size_per_group(int(a.day7) / int(a.users), int(a.day7) / int(a.users) - 0.01)
    out["recommendation"] = recommend(out["day7"])
    return out


def write_results(r):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    g = r["groups"]
    rows = []
    for name, key, col in (("1-day retention", "day1", "day1"), ("7-day retention", "day7", "day7")):
        res = r[key]
        rows.append(
            {
                "metric": name,
                "gate_30": round(g.iloc[0][col] / g.iloc[0].users, 4),
                "gate_40": round(g.iloc[1][col] / g.iloc[1].users, 4),
                "difference": round(res["diff"], 4),
                "ci_low": round(res["ci_low"], 4),
                "ci_high": round(res["ci_high"], 4),
                "p_value": round(res["p_value"], 4),
            }
        )
    pd.DataFrame(rows).to_csv(out / "ab_results.csv", index=False)
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    d7 = r["day7"]
    ax.errorbar([d7["diff"] * 100], [0], xerr=[[(d7["diff"] - d7["ci_low"]) * 100], [(d7["ci_high"] - d7["diff"]) * 100]], fmt="o", color="#b91c1c", capsize=4)
    ax.axvline(0, color="#475569", linewidth=1)
    ax.set_yticks([])
    ax.set_xlabel("Change in 7-day retention, gate_40 minus gate_30 (points)")
    ax.set_title("7-day retention: difference and 95% interval")
    fig.tight_layout()
    fig.savefig(out / "day7_difference.png", dpi=110)
    plt.close(fig)
    d1 = r["day1"]
    (out / "recommendation.md").write_text(
        "\n".join(
            [
                "# Recommendation (one page)",
                "",
                "Question: should the first gate move from level 30 to level 40?",
                "Data: a generated stand-in shaped like the public Cookie Cats experiment, not the public file.",
                "",
                f"- Users after cleaning: {r['rows_after']:,} ({r['rows_before'] - r['rows_after']} rows removed: repeated users and {r['outliers_removed']} impossible round count)",
                f"- Split between groups: {g.iloc[0].users:,} and {g.iloc[1].users:,}; sample-ratio p-value {r['split']['p_value']:.2f} (a split problem would show a tiny number)",
                f"- 1-day retention: {d1['diff'] * 100:+.2f} points, p = {d1['p_value']:.3f}",
                f"- 7-day retention: {d7['diff'] * 100:+.2f} points (95% interval {d7['ci_low'] * 100:+.2f} to {d7['ci_high'] * 100:+.2f}), p = {d7['p_value']:.4f}",
                f"- Users needed in each group to see a one-point drop in 7-day retention: {r['needed_per_group']:,}",
                "",
                f"**Recommendation:** {r['recommendation']}",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main():
    r = analyse(make_experiment())
    write_results(r)
    print(SEEDED, r["rows_before"], "->", r["rows_after"], "day7", r["day7"], r["recommendation"])


if __name__ == "__main__":
    sys.exit(main())
