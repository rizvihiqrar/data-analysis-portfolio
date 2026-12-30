"""Build the feedback card: check a recorded grouping of customer comments against a fixed theme list."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cards.feedback_themes.generate import BUILT_IN_FAULTS, load_run, make_comments, theme_table
from common.db import connect, load, read_queries

HERE = Path(__file__).parent


def check_run(run, comments, themes):
    """Check one recorded run. Returns the problems found and the per-theme counts."""
    con = connect()
    assignments = pd.DataFrame(run["assignments"], columns=["comment_id", "theme"])
    quotes = pd.DataFrame([(t["label"], q) for t in run["themes"] for q in t["quotes"]], columns=["theme", "quote"])
    load(con, {"comments": comments[["comment_id", "text"]], "themes": themes, "assignments_raw": assignments, "quotes": quotes})
    q = read_queries(HERE / "checks.sql")
    con.execute(q["load_assignments"])
    out = {name: con.execute(q[name]).fetchdf() for name in ("unassigned", "assigned_twice", "unknown_ids", "off_list", "theme_counts", "quote_check")}
    # A theme the run summarised must be on the list too.
    out["off_list_summaries"] = sorted(set(t["label"] for t in run["themes"]) - set(themes["theme"]))
    out["altered_quotes"] = out["quote_check"][~out["quote_check"]["found"]].reset_index(drop=True)
    problems = []
    for cid in out["unassigned"]["comment_id"]:
        problems.append(("not assigned", cid, ""))
    for r in out["assigned_twice"].itertuples():
        problems.append(("assigned twice", r.comment_id, r.themes))
    for r in out["unknown_ids"].itertuples():
        problems.append(("unknown comment", r.comment_id, r.theme))
    for r in out["off_list"].itertuples():
        problems.append(("theme not on the list", r.comment_id, r.theme))
    for label in out["off_list_summaries"]:
        problems.append(("summary theme not on the list", "", label))
    for r in out["altered_quotes"].itertuples():
        problems.append(("quote not word for word", "", f"{r.theme}: {r.quote}"))
    out["problems"] = pd.DataFrame(problems, columns=["problem", "comment_id", "detail"])
    return out


def agreement(run, comments):
    """Second proof: how often the run's single label matches the answer key built with the comments."""
    key = dict(zip(comments["comment_id"], comments["answer_key"]))
    first = {}
    for a in run["assignments"]:
        first.setdefault(a["comment_id"], a["theme"])
    same = sum(1 for cid, label in first.items() if key.get(cid) == label)
    return same, len(first)


def fault_counts(result):
    """The faults found, in the same terms as BUILT_IN_FAULTS."""
    return {
        "missing_assignments": len(result["unassigned"]),
        "double_assignments": len(result["assigned_twice"]),
        "unknown_comment_ids": len(result["unknown_ids"]),
        "off_list_labels": len(result["off_list"]),
        "altered_quotes": len(result["altered_quotes"]),
    }


def write_results(comments, steady, faulty):
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    s_same, s_n = agreement(load_run("steady"), comments)
    steady["theme_counts"].to_csv(out / "theme_counts.csv", index=False)
    faulty["problems"].to_csv(out / "faulty_run_problems.csv", index=False)
    counts = steady["theme_counts"]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.barh(counts["theme"][::-1], counts["comments"][::-1], color="#0f766e")
    for y, v in enumerate(counts["comments"][::-1]):
        ax.text(v, y, f" {v}", va="center", fontsize=8)
    ax.set_title("Comments per theme (checked run)")
    fig.tight_layout()
    fig.savefig(out / "theme_counts.png", dpi=110)
    plt.close(fig)
    found = fault_counts(faulty)
    lines = [
        "# Feedback themes summary",
        "",
        "Mock customer comments for a to-do app, grouped by a recorded stand-in model and checked against a fixed list of 8 themes.",
        "",
        f"- Comments: {len(comments)}",
        f"- Checked run: {steady['theme_counts']['comments'].sum()} of {len(comments)} comments assigned exactly once, {len(steady['problems'])} problems",
        f"- Checked run agrees with the answer key on {s_same} of {s_n} comments",
        f"- Faulty run: {len(faulty['problems'])} problems found; built-in faults found {sum(found.values())} of {sum(BUILT_IN_FAULTS.values())}",
        "",
        "| Fault | Built in | Found |",
        "|---|---:|---:|",
    ]
    for name, n in BUILT_IN_FAULTS.items():
        lines.append(f"| {name.replace('_', ' ')} | {n} | {found[name]} |")
    lines += ["", "| Theme | Comments |", "|---|---:|"]
    for r in counts.itertuples():
        lines.append(f"| {r.theme} | {r.comments} |")
    (out / "feedback_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    comments, themes = make_comments(), theme_table()
    # The recorded runs are read as they are, so a real model's output saved in the same shape can be checked here.
    steady = check_run(load_run("steady"), comments, themes)
    faulty = check_run(load_run("faulty"), comments, themes)
    write_results(comments, steady, faulty)
    same, n = agreement(load_run("steady"), comments)
    print(f"checked run: {len(steady['problems'])} problems, agrees with the answer key on {same} of {n}; faulty run: {len(faulty['problems'])} problems")


if __name__ == "__main__":
    sys.exit(main())
