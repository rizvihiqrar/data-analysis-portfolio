import json
import re
from pathlib import Path

import pandas as pd
import pytest

from cards.feedback_themes import generate
from cards.feedback_themes.generate import BUILT_IN_FAULTS, THEMES, faulty_run, make_comments, stand_in_label, steady_run, theme_table
from cards.feedback_themes.run import agreement, check_run, fault_counts

CARD = Path(generate.__file__).parent
HAND_THEMES = pd.DataFrame({"theme": ["Sync", "Pricing"], "definition": ["a", "b"]})
HAND_COMMENTS = pd.DataFrame(
    {
        "comment_id": ["c1", "c2", "c3", "c4"],
        "text": ["Tasks do not sync to my laptop", "I was charged twice", "Sync is slow on my tablet", "The plan costs too much"],
        "answer_key": ["Sync", "Pricing", "Sync", "Pricing"],
    }
)


def hand_run(**changes):
    run = {
        "model": "hand",
        "themes": [
            {"label": "Sync", "summary": "", "quotes": ["Tasks do not sync"]},
            {"label": "Pricing", "summary": "", "quotes": ["I was charged"]},
        ],
        "assignments": [
            {"comment_id": "c1", "theme": "Sync"},
            {"comment_id": "c2", "theme": "Pricing"},
            {"comment_id": "c3", "theme": "Sync"},
            {"comment_id": "c4", "theme": "Pricing"},
        ],
    }
    run.update(changes)
    return run


def kinds(run):
    return check_run(run, HAND_COMMENTS, HAND_THEMES)["problems"]["problem"].tolist()


@pytest.fixture(scope="module")
def comments():
    return make_comments()


@pytest.fixture(scope="module")
def steady(comments):
    return check_run(generate.load_run("steady"), comments, theme_table())


@pytest.fixture(scope="module")
def faulty(comments):
    return check_run(generate.load_run("faulty"), comments, theme_table())


def test_a_hand_made_run_that_is_right_has_no_problems():
    r = check_run(hand_run(), HAND_COMMENTS, HAND_THEMES)
    assert r["problems"].empty
    assert dict(zip(r["theme_counts"]["theme"], r["theme_counts"]["comments"])) == {"Sync": 2, "Pricing": 2}


def test_a_comment_with_no_label_is_found():
    run = hand_run()
    run["assignments"] = run["assignments"][:3]
    r = check_run(run, HAND_COMMENTS, HAND_THEMES)
    assert r["unassigned"]["comment_id"].tolist() == ["c4"]
    assert kinds(run) == ["not assigned"]


def test_a_comment_with_two_labels_is_found():
    run = hand_run()
    run["assignments"].append({"comment_id": "c1", "theme": "Pricing"})
    r = check_run(run, HAND_COMMENTS, HAND_THEMES)
    assert r["assigned_twice"]["comment_id"].tolist() == ["c1"]
    assert r["assigned_twice"]["themes"].tolist() == ["Pricing + Sync"]
    # Counted once under each theme it was put in, never twice under one.
    assert r["theme_counts"]["comments"].sum() == 5


def test_the_same_label_twice_for_one_comment_is_also_found():
    run = hand_run()
    run["assignments"].append({"comment_id": "c1", "theme": "Sync"})
    assert kinds(run) == ["assigned twice"]


def test_a_label_for_a_comment_that_does_not_exist_is_found():
    run = hand_run()
    run["assignments"].append({"comment_id": "c9", "theme": "Sync"})
    assert kinds(run) == ["unknown comment"]
    # A label for a comment that does not exist is not counted under its theme.
    assert check_run(run, HAND_COMMENTS, HAND_THEMES)["theme_counts"]["comments"].sum() == 4


def test_a_theme_that_is_not_on_the_list_is_found_and_the_comment_is_still_unlisted_for_it():
    run = hand_run()
    run["assignments"][3]["theme"] = "Billing"
    r = check_run(run, HAND_COMMENTS, HAND_THEMES)
    assert r["off_list"]["theme"].tolist() == ["Billing"]
    assert kinds(run) == ["theme not on the list"]


def test_a_summary_theme_that_is_not_on_the_list_is_found():
    run = hand_run()
    run["themes"].append({"label": "Delight", "summary": "", "quotes": []})
    assert kinds(run) == ["summary theme not on the list"]


def test_a_quote_must_be_word_for_word():
    run = hand_run()
    run["themes"][0]["quotes"] = ["Tasks never sync"]
    assert kinds(run) == ["quote not word for word"]
    run["themes"][0]["quotes"] = ["tasks do not sync"]  # different capital letter
    assert kinds(run) == ["quote not word for word"]


def test_a_quote_must_come_from_a_comment_under_the_same_theme():
    run = hand_run()
    run["themes"][0]["quotes"] = ["I was charged"]  # a real quote, but of a Pricing comment
    assert kinds(run) == ["quote not word for word"]


def test_the_theme_list_is_the_fixed_eight_with_a_definition_each():
    t = theme_table()
    assert len(t) == 8 and t["theme"].is_unique
    assert all(t["definition"].str.len() > 10)
    assert list(t["theme"]) == [name for name, _ in THEMES]


def test_the_comments_are_240_with_30_per_theme_and_unique_ids(comments):
    assert len(comments) == 240
    assert comments["comment_id"].is_unique
    assert comments["comment_id"].iloc[0] == "c001" and comments["comment_id"].iloc[-1] == "c240"
    assert comments["answer_key"].value_counts().to_dict() == {name: 30 for name, _ in THEMES}
    assert comments["text"].str.contains("Also, ").sum() == generate.MIXED


def test_the_comments_are_the_same_every_time_and_change_with_the_start(comments):
    assert make_comments().equals(comments)
    assert not make_comments(seed=22).equals(comments)


def test_the_stand_in_model_picks_the_most_keywords_the_first_on_a_tie_and_design_for_none():
    assert stand_in_label("My reminder and alert came late") == "Reminders"
    assert stand_in_label("Export to CSV is slow") == "Import and export"  # 2 export hits beat 1 speed hit
    assert stand_in_label("The reminder did not sync") == "Reminders"  # tie: first theme listed wins
    assert stand_in_label("Hello there") == "Design"


def test_the_checked_run_assigns_every_comment_once_with_no_problems(steady, comments):
    assert steady["problems"].empty
    assert steady["theme_counts"]["comments"].sum() == 240
    ids = [a["comment_id"] for a in generate.load_run("steady")["assignments"]]
    assert sorted(ids) == sorted(comments["comment_id"])


def test_the_checked_run_agrees_with_the_answer_key_on_231_of_240(comments):
    assert agreement(generate.load_run("steady"), comments) == (231, 240)


def test_every_disagreement_with_the_answer_key_is_a_comment_that_mentions_two_themes(comments):
    first = {a["comment_id"]: a["theme"] for a in generate.load_run("steady")["assignments"]}
    wrong = {r.comment_id for r in comments.itertuples() if first[r.comment_id] != r.answer_key}
    mixed = set(comments[comments["text"].str.contains("Also, ")]["comment_id"])
    assert len(wrong) == 9 and wrong <= mixed


def test_the_committed_result_tables_are_what_the_checks_give_now(steady, faulty):
    results = CARD / "results"
    assert (results / "theme_counts.csv").read_text(encoding="utf-8").splitlines() == steady["theme_counts"].to_csv(index=False).splitlines()
    assert (results / "faulty_run_problems.csv").read_text(encoding="utf-8").splitlines() == faulty["problems"].to_csv(index=False).splitlines()


def test_a_dropped_in_run_is_read_as_it_is(tmp_path, comments):
    run = generate.load_run("steady")
    run["assignments"] = run["assignments"][:-1]
    (tmp_path / "x.json").write_text(json.dumps(run), encoding="utf-8")
    loaded = json.loads((tmp_path / "x.json").read_text(encoding="utf-8"))
    assert len(check_run(loaded, comments, theme_table())["unassigned"]) == 1


def test_every_built_in_fault_in_the_faulty_run_is_found(faulty):
    assert fault_counts(faulty) == BUILT_IN_FAULTS
    assert len(faulty["problems"]) == sum(BUILT_IN_FAULTS.values()) == 20
    assert set(faulty["problems"]["problem"]) == {"not assigned", "assigned twice", "unknown comment", "theme not on the list", "quote not word for word"}


def test_the_recorded_runs_are_what_the_generator_writes_now(comments):
    for name, build in (("steady", steady_run), ("faulty", faulty_run)):
        assert json.loads((CARD / "recorded" / f"{name}.json").read_text(encoding="utf-8")) == build(comments)


def test_the_results_summary_says_what_the_checks_give(steady, faulty):
    text = (CARD / "results" / "feedback_summary.md").read_text(encoding="utf-8")
    assert "240 of 240 comments assigned exactly once, 0 problems" in text
    assert f"{len(faulty['problems'])} problems found; built-in faults found 20 of 20" in text
    for name, n in BUILT_IN_FAULTS.items():
        assert f"| {name.replace('_', ' ')} | {n} | {n} |" in text


def test_the_card_text_uses_the_agreed_words():
    banned = re.compile(r"made[- ]up|invented|seeded|planted|fabricated|fake", re.I)
    for f in [CARD / "README.md", CARD / "results" / "feedback_summary.md"]:
        assert not banned.search(f.read_text(encoding="utf-8")), f
