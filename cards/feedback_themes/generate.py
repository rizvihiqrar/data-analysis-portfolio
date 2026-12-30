"""Mock customer comments for a to-do app, a fixed theme list, and two recorded runs of a stand-in grouping model.

Nothing here calls an AI service. The 'model' is a keyword scorer, written out as recorded JSON so a real model's
output can be dropped into the same shape. The faulty run has a known number of each fault, so a test can check
that every one is found.
"""
import json
import random
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
RECORDED = HERE / "recorded"

# The fixed theme list: every label a run uses must be one of these.
THEMES = [
    ("Reminders", "Alerts that arrive late, twice or not at all"),
    ("Sync", "Changes that do not appear on another device"),
    ("Pricing", "Plan cost, billing and free-plan limits"),
    ("Sharing", "Sharing lists and working with other people"),
    ("Search", "Finding tasks and lists"),
    ("Import and export", "Moving tasks in from or out to other tools"),
    ("Speed", "Slow opening, scrolling or saving"),
    ("Design", "Looks, layout, colours and dark mode"),
]

# Plain keywords for the stand-in model; the first theme with the most hits wins a tie.
KEYWORDS = {
    "Reminders": ["reminder", "alert", "notification", "snooze"],
    "Sync": ["sync", "other device", "each device", "tablet", "laptop"],
    "Pricing": ["price", "plan", "billing", "charged", "subscription"],
    "Sharing": ["share", "shared", "invite", "teammate", "access"],
    "Search": ["search", "find", "filter"],
    "Import and export": ["import", "export", "csv", "spreadsheet"],
    "Speed": ["slow", "lag", "freeze", "loading"],
    "Design": ["dark mode", "layout", "colour", "font", "ugly"],
}

PHRASES = {
    "Reminders": [
        "The reminder for my morning task showed up three hours late",
        "I get every notification twice and have to dismiss both",
        "Snooze never works the first time I tap it",
        "A reminder I set for Friday did not go off at all",
        "The alert sound is too quiet to hear on the bus",
    ],
    "Sync": [
        "Tasks I add on my phone take ages to appear on my laptop",
        "Sync stopped working after the last update",
        "A task I finished on my tablet is still open on my phone",
        "My lists look different on each device",
        "I had to sign in again to make the other device catch up",
    ],
    "Pricing": [
        "The Plus plan costs too much for what it adds",
        "I was charged twice this month and need a refund",
        "The free plan stops at 5 lists, which is not enough",
        "I could not find where to cancel my subscription",
        "Billing emails come with no invoice attached",
    ],
    "Sharing": [
        "I cannot invite a teammate to a shared list",
        "The share link opens a blank page for my friend",
        "Everyone on a shared list sees my private notes",
        "I want to give one person view-only access",
        "My teammate's changes overwrite mine on the shared list",
    ],
    "Search": [
        "Search does not find tasks that are already done",
        "I wish I could filter the list by due date",
        "Searching for a word returns nothing even though it is there",
        "I cannot find an old list I archived",
        "The filter forgets my choice every time I close the app",
    ],
    "Import and export": [
        "The CSV export drops the due dates",
        "I could not import my tasks from a spreadsheet",
        "Export to CSV puts everything in one column",
        "Importing from my old app lost the tags",
        "I want to export one list, not all of them",
    ],
    "Speed": [
        "The app is slow to open on my older phone",
        "Scrolling a long list has a lot of lag",
        "Saving a task freezes the screen for a few seconds",
        "Loading my lists takes more than ten seconds",
        "The whole app feels slow since the update",
    ],
    "Design": [
        "Dark mode is too dark and the grey text is hard to read",
        "The layout of the task page feels crowded",
        "I would like a bigger font option",
        "The colours for priorities all look the same to me",
        "The new look is ugly compared with the old one",
    ],
}

OPENERS = ["", "Honestly, ", "Please fix this: ", "Update: ", "Love the app, but ", "Not sure if it is just me, but "]
CLOSERS = ["", ".", ". Thanks", ". This has happened more than once", ". Using version 4.2", ". Please look into it"]
SOURCES = ["app review", "email", "chat"]
PER_THEME = 30
MIXED = 12  # comments that mention a second theme as well; the first theme is the main one


def make_comments(seed=21):
    """240 comments, 30 for each theme, with one main theme each (the answer key). Twelve also mention a second theme."""
    rng = random.Random(seed)
    names = [t for t, _ in THEMES]
    rows = []
    for theme in names:
        for k in range(PER_THEME):
            text = rng.choice(OPENERS) + PHRASES[theme][k % len(PHRASES[theme])] + rng.choice(CLOSERS)
            rows.append({"theme": theme, "text": text, "source": rng.choice(SOURCES)})
    rng.shuffle(rows)
    for row in rng.sample(rows, MIXED):
        other = rng.choice([n for n in names if n != row["theme"]])
        row["text"] = row["text"].rstrip(" .") + ". Also, " + PHRASES[other][0][0].lower() + PHRASES[other][0][1:]
    df = pd.DataFrame(rows)
    df.insert(0, "comment_id", [f"c{i + 1:03d}" for i in range(len(df))])
    df = df.rename(columns={"theme": "answer_key"})
    return df


def theme_table():
    return pd.DataFrame(THEMES, columns=["theme", "definition"])


def stand_in_label(text):
    """The stand-in model: the theme with the most keyword hits; the first one listed wins a tie; Design if none."""
    low = text.lower()
    best, best_hits = "Design", 0
    for theme, words in KEYWORDS.items():
        hits = sum(low.count(w) for w in words)
        if hits > best_hits:
            best, best_hits = theme, hits
    return best


def steady_run(comments):
    """What a well-behaved grouping run records: one label per comment, one verbatim quote per theme."""
    assignments = [{"comment_id": r.comment_id, "theme": stand_in_label(r.text)} for r in comments.itertuples()]
    return _with_themes("stub-grouper-steady", comments, assignments)


def _short(text, limit=60):
    """The start of a comment, cut at a word boundary, so it can be checked word for word."""
    if len(text) <= limit:
        return text.rstrip(" ,.:")
    return text[:limit].rsplit(" ", 1)[0].rstrip(" ,.:")


def _with_themes(model, comments, assignments):
    by_id = dict(zip(comments.comment_id, comments.text))
    themes = []
    for theme, _ in THEMES:
        ids = [a["comment_id"] for a in assignments if a["theme"] == theme and a["comment_id"] in by_id]
        quote = _short(by_id[ids[0]]) if ids else ""
        themes.append({"label": theme, "summary": f"{len(ids)} comments about {theme.lower()}", "quotes": [quote] if quote else []})
    return {"model": model, "themes": themes, "assignments": assignments}


# Faults put into the faulty run, each with a known count.
BUILT_IN_FAULTS = {"missing_assignments": 6, "double_assignments": 3, "unknown_comment_ids": 2, "off_list_labels": 5, "altered_quotes": 4}


def faulty_run(comments):
    run = steady_run(comments)
    texts = dict(zip(comments.comment_id, comments.text))
    a = run["assignments"]
    # Faults go on comments that no quote is taken from, so each fault is counted once and only once.
    # The slices below must be full-length, or a fault would quietly be left out.
    quoted = {x["comment_id"] for t in run["themes"] for x in a if t["quotes"] and x["theme"] == t["label"] and t["quotes"][0] in texts[x["comment_id"]]}
    free = [x for x in a if x["comment_id"] not in quoted]
    # Missing: six comments get no label.
    dropped = {x["comment_id"] for x in free[10:16]}
    a[:] = [x for x in a if x["comment_id"] not in dropped]
    free = [x for x in free if x["comment_id"] not in dropped]
    # Double: three comments are placed in a second theme as well.
    for x in list(free[40:43]):
        other = next(t for t, _ in THEMES if t != x["theme"])
        a.append({"comment_id": x["comment_id"], "theme": other})
    # Unknown ids: two labels for comments that do not exist.
    a.append({"comment_id": "c999", "theme": "Sync"})
    a.append({"comment_id": "c1000", "theme": "Pricing"})
    # Off-list labels: five labels that are not on the fixed list.
    assert len(free) > 105, "not enough comments to place every built-in fault"
    off = ["Pricing worries", "Pricing worries", "Billing", "UI", "UI"]
    for x, label in zip(free[100:105], off):
        x["theme"] = label
    # Altered quotes: four quotes that are no longer word for word.
    for t in run["themes"][:4]:
        if t["quotes"]:
            words = t["quotes"][0].split(" ")
            t["quotes"] = [" ".join(words[:-1] + ["always"])]
    run["model"] = "stub-grouper-faulty"
    return run


def write_recorded():
    comments = make_comments()
    RECORDED.mkdir(exist_ok=True)
    for name, run in (("steady", steady_run(comments)), ("faulty", faulty_run(comments))):
        (RECORDED / f"{name}.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")


def load_run(name):
    return json.loads((RECORDED / f"{name}.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    write_recorded()
