import pandas as pd
import pytest

from cards.funnel.generate import SEEDED, make_events
from cards.funnel.run import analyse, never_larger


def hand_made():
    """Ten sessions worked out by hand: 10 view, 6 cart, 3 checkout, 2 purchase."""
    rows = []
    t0 = pd.Timestamp("2024-06-01 10:00:00")
    plan = {1: 4, 2: 4, 3: 3, 4: 2, 5: 2, 6: 2, 7: 1, 8: 1, 9: 1, 10: 1}  # last step reached, 1 = view only
    steps = ["view_item", "add_to_cart", "begin_checkout", "purchase"]
    for sid, last in plan.items():
        for k in range(last):
            rows.append((sid, steps[k], t0 + pd.Timedelta(minutes=k)))
    events = pd.DataFrame(rows, columns=["session_id", "event_name", "event_time"])
    sessions = pd.DataFrame({"session_id": list(plan), "device": ["mobile"] * 5 + ["desktop"] * 5})
    return events, sessions


def test_hand_checked_funnel():
    r = analyse(*hand_made())
    assert r["strict"]["sessions"].tolist() == [10, 6, 3, 2]
    assert r["step_rates"] == [None, 0.6, 0.5, 0.6667]
    assert r["overall_rate"] == 0.2
    assert r["skipped"].empty


def test_never_larger_rule_flags_a_bad_funnel():
    assert never_larger([100, 40, 45]) == [(3, 45, 40)]
    assert never_larger([100, 40, 40, 10]) == []


@pytest.fixture(scope="module")
def result():
    return analyse(*make_events())


def test_every_seeded_skip_is_found(result):
    skipped = result["skipped"]
    assert len(skipped) == SEEDED["purchase_without_checkout"] + SEEDED["cart_without_view"]
    counts = skipped["problem"].value_counts().to_dict()
    assert counts["purchase without checkout"] == SEEDED["purchase_without_checkout"]
    assert counts["add to cart without a view"] == SEEDED["cart_without_view"]


def test_repeated_events_are_removed(result):
    assert result["events_before"] - result["events_after"] == SEEDED["duplicate_events"]


def test_strict_counts_are_never_larger_than_the_step_before(result):
    assert result["strict_violations"] == []


def test_naive_purchases_overstate_by_the_seeded_skips(result):
    naive = dict(zip(result["naive"]["step"], result["naive"]["sessions"]))
    strict = dict(zip(result["strict"]["step"], result["strict"]["sessions"]))
    assert naive["purchase"] - strict["purchase"] == SEEDED["purchase_without_checkout"]


def test_device_totals_add_up(result):
    assert result["by_device"]["viewed"].sum() == result["strict"]["sessions"].iloc[0]
    assert result["by_device"]["purchased"].sum() == result["strict"]["sessions"].iloc[-1]
