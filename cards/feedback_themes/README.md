# Card 8: AI Feedback Themes, Checked

[← All cards](../../README.md)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 240 of 240 comments assigned once to a listed theme (231 agree with the answer key); 20 of 20 built-in faults found | Mock | 22 | `python -m cards.feedback_themes.run` |

**Question:** when an AI groups customer comments into themes, can you trust the grouping: is every comment placed exactly once, is every theme on the agreed list, and is every quote really in a comment?

**Data:** mock (`generate.py`, fixed start 21): 240 comments about a mock to-do app, 30 for each of 8 themes (Reminders, Sync, Pricing, Sharing, Search, Import and export, Speed, Design), each with an answer key. Twelve comments also mention a second theme. No AI service is called. The grouping is a recorded run of a stand-in model that scores keywords, saved as JSON in `recorded/` so a real model's output can be dropped into the same shape (a label for each comment, and a short quote for each theme).

**What the SQL does** (`checks.sql`): find comments with no label; find comments with more than one label; find labels for a comment that is not in the file; find labels that are not on the fixed theme list; count comments per theme; and check that each theme's quote appears word for word in a comment the run put under that theme.

**Answer (see `results/feedback_summary.md`):** the checked run puts all 240 comments under a listed theme exactly once, with no problems, and agrees with the answer key on 231 of 240 (the nine differences are comments that mention two themes). The faulty run has 20 built-in faults, and the checks find all 20: 6 comments with no label, 3 with two labels, 2 labels for comments that do not exist, 5 labels not on the list (`Pricing worries`, `Billing`, `UI`) and 4 quotes that are no longer word for word.

**Limits:** the check proves the grouping is complete, on the list and quoted truthfully; it does not prove each label is the best one. The 231 of 240 agreement is against a mock answer key. The stand-in model is a keyword scorer, so the numbers show how the check behaves, not how a real model performs.

**Run it:** `python -m cards.feedback_themes.run`. **Tests:** `tests/test_feedback_themes.py` (22): four comments worked out by hand, one test for each kind of fault, the fixed theme list, the comments and recorded runs rebuilt from the script, and the figures in the results page. Six deliberate breaks of the SQL (each query changed once, then put back) each made at least one test fail.
