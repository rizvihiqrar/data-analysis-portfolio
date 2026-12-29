import math

import pandas as pd
import pytest
from scipy import stats

from cards.ab_test.generate import SEEDED, make_experiment
from cards.ab_test.run import analyse
from cards.ab_test.stats import recommend, sample_ratio_check, sample_size_per_group, two_proportion_z


def test_z_test_against_a_hand_calculation():
    r = two_proportion_z(200, 1000, 250, 1000)
    # pooled p = 0.225, se = sqrt(0.225 * 0.775 * 0.002) = 0.018676, z = 0.05 / 0.018676
    assert r["z"] == pytest.approx(0.05 / math.sqrt(0.225 * 0.775 * 0.002), rel=1e-9)
    assert r["z"] == pytest.approx(2.6773, abs=1e-3)
    assert r["p_value"] == pytest.approx(0.00742, abs=1e-4)
    assert r["diff"] == pytest.approx(0.05)


def test_z_test_agrees_with_a_chi_square_test():
    r = two_proportion_z(1900, 10000, 1820, 10000)
    chi2, p, _, _ = stats.chi2_contingency([[1900, 8100], [1820, 8180]], correction=False)
    assert r["z"] ** 2 == pytest.approx(chi2, rel=1e-9)
    assert r["p_value"] == pytest.approx(p, rel=1e-9)


def test_confidence_interval_holds_the_difference():
    r = two_proportion_z(200, 1000, 250, 1000)
    assert r["ci_low"] < r["diff"] < r["ci_high"]
    assert r["ci_low"] == pytest.approx(0.05 - 1.959964 * math.sqrt(0.2 * 0.8 / 1000 + 0.25 * 0.75 / 1000), abs=1e-5)


def test_sample_size_against_the_textbook_formula():
    # (1.959964 + 0.841621)^2 * (0.10*0.90 + 0.12*0.88) / 0.02^2 = 3838.2, so 3839 users per group
    assert sample_size_per_group(0.10, 0.12) == 3839
    assert sample_size_per_group(0.10, 0.12, power=0.9) > 3839
    assert sample_size_per_group(0.10, 0.11) > sample_size_per_group(0.10, 0.12)
    with pytest.raises(ValueError):
        sample_size_per_group(0.1, 0.1)


def test_sample_ratio_check_flags_a_broken_split():
    assert sample_ratio_check(5000, 5000)["p_value"] == pytest.approx(1.0)
    assert sample_ratio_check(5000, 5400)["p_value"] < 0.001


def test_recommendation_wording():
    assert recommend({"p_value": 0.30, "diff": -0.01}).startswith("No clear difference")
    assert "worse" in recommend({"p_value": 0.001, "diff": -0.01})
    assert "improved" in recommend({"p_value": 0.001, "diff": 0.01})


@pytest.fixture(scope="module")
def result():
    return analyse(make_experiment())


def test_cleaning_removes_exactly_the_seeded_rows(result):
    assert result["rows_before"] - result["rows_after"] == SEEDED["duplicate_users"] + SEEDED["absurd_outliers"]
    assert result["outliers_removed"] == SEEDED["absurd_outliers"]


def test_groups_come_from_one_user_each(result):
    assert result["groups"]["users"].sum() == result["rows_after"]


def test_split_is_not_broken_and_effect_is_found(result):
    assert result["split"]["p_value"] > 0.01
    assert result["day7"]["diff"] < 0
    assert result["day7"]["p_value"] < 0.05
    assert result["day1"]["p_value"] > 0.05  # the day-1 gap is inside the noise
    assert result["recommendation"].startswith("The change made retention worse")


def test_hand_made_table_gives_hand_made_answers():
    frame = pd.DataFrame(
        {
            "userid": range(1, 9),
            "version": ["gate_30"] * 4 + ["gate_40"] * 4,
            "sum_gamerounds": [1, 2, 3, 4, 5, 6, 7, 20000],  # the last row is an impossible count
            "retention_1": [True, True, False, False, True, False, False, True],
            "retention_7": [True, False, False, False, True, True, False, False],
        }
    )
    r = analyse(frame)
    assert r["rows_after"] == 7
    g = r["groups"].set_index("version")
    assert g.loc["gate_30", "users"] == 4 and g.loc["gate_40", "users"] == 3
    assert g.loc["gate_30", "day7"] == 1 and g.loc["gate_40", "day7"] == 2
