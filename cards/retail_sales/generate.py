"""A made-up retail dataset with five tables and seeded dirty rows.

The clean data reconciles to the cent: every order's stored total equals the sum
of its item lines, and its payments add up to the same total. Dirty rows are
added on top, so a correct cleaning step must bring the books back to balance.
"""
import numpy as np
import pandas as pd

CITIES = ["Toronto", "Ottawa", "Hamilton", "London", "Windsor", "Kingston"]
CATEGORIES = {
    "Garden": [("Hand trowel", 12.50), ("Watering can", 24.00), ("Garden gloves", 9.75), ("Plant pots (set of 4)", 31.20)],
    "Kitchen": [("Chef knife", 58.00), ("Cutting board", 22.40), ("Tea kettle", 39.90), ("Mixing bowls", 27.30)],
    "Office": [("Desk lamp", 34.60), ("Notebook pack", 8.90), ("Pen set", 6.45), ("Monitor stand", 41.00)],
    "Outdoor": [("Camp mug", 11.20), ("Picnic blanket", 28.50), ("Water bottle", 15.80), ("Day pack", 64.00)],
}

# How many dirty rows of each kind the generator adds (the tests read these).
SEEDED = {
    "messy_city": 40,
    "duplicate_items": 25,
    "bad_quantity": 15,
    "orphan_product": 10,
}


def make_retail(seed=7, customers=300, orders=1200, dirty=True):
    rng = np.random.default_rng(seed)
    products = pd.DataFrame(
        [
            {"product_id": 100 + ci * 10 + j, "name": name, "category": category, "unit_price": price}
            for ci, (category, rows) in enumerate(CATEGORIES.items())
            for j, (name, price) in enumerate(rows)
        ]
    )
    cust = pd.DataFrame(
        {
            "customer_id": np.arange(1, customers + 1),
            "name": [f"Customer {n:04d}" for n in range(1, customers + 1)],
            "city": rng.choice(CITIES, customers),
            "signup_date": pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 120, customers), unit="D"),
        }
    )
    order_rows, item_rows, pay_rows = [], [], []
    item_id = payment_id = 1
    for order_id in range(1, orders + 1):
        customer_id = int(rng.integers(1, customers + 1))
        date = pd.Timestamp("2024-03-01") + pd.Timedelta(days=int(rng.integers(0, 120)))
        picks = rng.choice(len(products), size=int(rng.integers(1, 5)), replace=False)
        total = 0.0
        for p in picks:
            quantity = int(rng.integers(1, 4))
            price = float(products.loc[p, "unit_price"])
            line = round(quantity * price, 2)
            total += line
            item_rows.append((item_id, order_id, int(products.loc[p, "product_id"]), quantity, price, line))
            item_id += 1
        total = round(total, 2)
        order_rows.append((order_id, customer_id, date, total, "paid"))
        first = round(total / 2, 2)
        for amount, method in ((first, "card"), (round(total - first, 2), "card")):
            pay_rows.append((payment_id, order_id, amount, method))
            payment_id += 1
    orders_df = pd.DataFrame(order_rows, columns=["order_id", "customer_id", "order_date", "order_total", "status"])
    items = pd.DataFrame(item_rows, columns=["item_id", "order_id", "product_id", "quantity", "unit_price", "line_total"])
    payments = pd.DataFrame(pay_rows, columns=["payment_id", "order_id", "amount", "method"])
    tables = {"customers": cust, "products": products, "orders": orders_df, "order_items": items, "payments": payments}
    if dirty:
        tables = add_dirt(tables, rng)
    return tables


def add_dirt(tables, rng):
    cust = tables["customers"].copy()
    items = tables["order_items"].copy()
    next_id = int(items["item_id"].max()) + 1
    # 1. messy city spelling: stray spaces and capitals
    pick = rng.choice(len(cust), SEEDED["messy_city"], replace=False)
    for k, row in enumerate(pick):
        city = cust.iloc[row, cust.columns.get_loc("city")]
        cust.iloc[row, cust.columns.get_loc("city")] = ["  " + city.lower() + " ", city.upper(), city.lower()][k % 3]
    extra = []
    # 2. duplicate item lines (the same order, product and quantity again)
    for row in rng.choice(len(items), SEEDED["duplicate_items"], replace=False):
        dup = items.iloc[row].to_dict()
        dup["item_id"] = next_id
        next_id += 1
        extra.append(dup)
    # 3. a line with a zero or negative quantity
    for row in rng.choice(len(items), SEEDED["bad_quantity"], replace=False):
        base = items.iloc[row].to_dict()
        base["item_id"] = next_id
        next_id += 1
        base["product_id"] = 100  # not a duplicate of the original line
        base["quantity"] = -1 if next_id % 2 else 0
        base["line_total"] = round(base["quantity"] * base["unit_price"], 2)
        extra.append(base)
    # 4. a line whose product is not in the product list
    for row in rng.choice(len(items), SEEDED["orphan_product"], replace=False):
        base = items.iloc[row].to_dict()
        base["item_id"] = next_id
        next_id += 1
        base["product_id"] = 999
        base["quantity"] = 1
        base["line_total"] = base["unit_price"]
        extra.append(base)
    items = pd.concat([items, pd.DataFrame(extra)], ignore_index=True)
    return {**tables, "customers": cust, "order_items": items}
