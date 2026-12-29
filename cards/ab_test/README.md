# Card 3: A/B Test Evaluation

[← All cards](../../README.md) · ![Data: Generated stand-in](https://img.shields.io/badge/data-generated%20stand--in-lightgrey) ![Tests: 10](https://img.shields.io/badge/tests-10-brightgreen)

| Proof number | Data | Tests | Run it |
|---|---|---|---|
| 7-day retention -0.83 percentage points, p = 0.0013 (clear, but a small change) | Generated stand-in | 10 | `python -m cards.ab_test.run` |

**Question:** moving the first gate in a mobile game from level 30 to level 40, does players coming back change?

**Data: a generated stand-in, not the public file.** The public Cookie Cats dataset sits behind a Kaggle sign-in, so this card uses 90,189 generated players (seed 5) whose group sizes and retention rates are set close to the published ones. Every row is random. Nothing here is a finding about the real game or the real data. Twenty repeated players and one impossible round count (49,854) are built in.

**What it does:** SQL cleans the table (drop repeats and the impossible count); small tested Python functions in `stats.py` do the maths: a two-proportion z test with a 95% interval, the users needed per group, a check that the 50/50 split itself is not broken, and a rule that turns the result into a sentence.

**Answer (see `results/recommendation.md`):** 7-day retention fell 0.83 points (95% interval -1.34 to -0.33, p = 0.0013); 1-day retention moved -0.43 points (p = 0.20, inside the noise). Recommendation: keep the gate at level 30.

**Limits:** one metric is the decision metric (7-day retention) and it was chosen before looking; no multiple-comparison correction; a stand-in cannot say anything about real players.

**Run it:** `python -m cards.ab_test.run`. **Tests:** `tests/test_ab_test.py` (10): the z test against a hand calculation and against a chi-square test, the sample size against the textbook formula, a deliberately broken split, every built-in fault removed.
