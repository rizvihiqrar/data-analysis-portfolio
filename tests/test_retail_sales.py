import pandas as pd
import pytest

from cards.retail_sales.generate import SEEDED, make_retail
from cards.retail_sales.run import analyse


def tiny():
    """Three orders worked out by hand: revenue 65.50."""
    products = pd.DataFrame(
        [(1, "Pen", "Office", 10.0), (2, "Mug", "Kitchen", 5.5)],
        columns=["product_id", "name", "category", "unit_price"],
    )
    customers = pd.DataFrame(
        [(1, "A", " toronto ", "2024-01-01"), (2, "B", "OTTAWA", "2024-01-02")],
        columns=["customer_id", "name", "city", "signup_date"],
    )
    orders = pd.DataFrame(
        [(1, 1, "2024-03-01", 30.0, "paid"), (2, 1, "2024-03-02", 10.0, "paid"), (3, 2, "2024-04-01", 25.5, "paid")],
        columns=["order_id", "customer_id", "order_date", "order_total", "status"],
    )
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    items = pd.DataFrame(
        [
            (1, 1, 1, 2, 10.0, 20.0),
            (2, 1, 1, 1, 10.0, 10.0),  # second line of the same product: not a duplicate (different quantity)
            (3, 2, 1, 1, 10.0, 10.0),
            (4, 3, 2, 3, 5.5, 16.5),
            (5, 3, 1, 1, 9.0, 9.0),
            (6, 3, 1, 1, 9.0, 9.0),  # exact duplicate of line 5: must be dropped, but then the order is short
        ],
        columns=["item_id", "order_id", "product_id", "quantity", "unit_price", "line_total"],
    )
    payments = pd.DataFrame(
        [(1, 1, 30.0, "card"), (2, 2, 10.0, "card"), (3, 3, 25.5, "card")],
        columns=["payment_id", "order_id", "amount", "method"],
    )
    return {"customers": customers, "products": products, "orders": orders, "order_items": items, "payments": payments}


def test_hand_checked_kpis():
    r = analyse(tiny())
    k = r["kpis"]
    assert k["revenue"] == 65.5
    assert k["orders"] == 3
    assert k["customers"] == 2
    assert k["avg_order_value"] == 21.83
    assert k["repeat_customer_rate"] == 0.5


def test_hand_checked_cleaning():
    r = analyse(tiny())
    assert r["rows_after_items"] == 5  # the exact duplicate is gone
    assert r["messy_cities_fixed"] == 2
    cities = dict(zip(r["by_city"]["city"], r["by_city"]["orders"]))
    assert cities == {"Toronto": 2, "Ottawa": 1}
    # order 3 has lines 16.50 + 9.00 = 25.50 once the duplicate is removed, so it balances
    assert r["unbalanced_after"] == 0
    assert r["unbalanced_before"] == 1


@pytest.fixture(scope="module")
def dirty_and_clean():
    dirty = analyse(make_retail(dirty=True))
    clean_tables = make_retail(dirty=False)
    return dirty, analyse(clean_tables), clean_tables


def test_every_seeded_dirty_row_is_removed(dirty_and_clean):
    dirty, clean, tables = dirty_and_clean
    injected = SEEDED["duplicate_items"] + SEEDED["bad_quantity"] + SEEDED["orphan_product"]
    assert dirty["rows_before"]["order_items"] == len(tables["order_items"]) + injected
    assert dirty["rows_after_items"] == len(tables["order_items"])
    assert dirty["messy_cities_fixed"] == SEEDED["messy_city"]


def test_books_do_not_balance_before_cleaning_and_do_after(dirty_and_clean):
    dirty, clean, _ = dirty_and_clean
    assert dirty["unbalanced_before"] > 0
    assert dirty["unbalanced_after"] == 0
    assert clean["unbalanced_before"] == 0  # the clean dataset was balanced from the start


def test_totals_match_after_cleaning(dirty_and_clean):
    dirty, clean, tables = dirty_and_clean
    truth = round(float(tables["orders"]["order_total"].sum()), 2)
    assert dirty["kpis"]["revenue"] == truth
    assert dirty["category_total"] == truth
    assert dirty["by_city"]["revenue"].sum().round(2) == truth


def test_same_seed_same_numbers():
    a = analyse(make_retail(seed=3))
    b = analyse(make_retail(seed=3))
    assert a["kpis"] == b["kpis"]
