"""A made-up web-shop events table with seeded tracking faults."""
import numpy as np
import pandas as pd

STEPS = ["view_item", "add_to_cart", "begin_checkout", "purchase"]
SEEDED = {"purchase_without_checkout": 30, "cart_without_view": 20, "duplicate_events": 15}


def make_events(seed=11, sessions=5000, dirty=True):
    rng = np.random.default_rng(seed)
    rows = []
    device = rng.choice(["mobile", "desktop"], sessions, p=[0.6, 0.4])
    # Desktop shoppers convert a little better than mobile ones.
    p_cart = np.where(device == "desktop", 0.34, 0.27)
    p_checkout = np.where(device == "desktop", 0.60, 0.50)
    p_buy = np.where(device == "desktop", 0.66, 0.58)
    start = pd.Timestamp("2024-06-01")
    for s in range(sessions):
        t = start + pd.Timedelta(seconds=int(rng.integers(0, 30 * 86400)))
        rows.append((s + 1, "view_item", t))
        if rng.random() < p_cart[s]:
            t += pd.Timedelta(seconds=int(rng.integers(20, 300)))
            rows.append((s + 1, "add_to_cart", t))
            if rng.random() < p_checkout[s]:
                t += pd.Timedelta(seconds=int(rng.integers(20, 300)))
                rows.append((s + 1, "begin_checkout", t))
                if rng.random() < p_buy[s]:
                    t += pd.Timedelta(seconds=int(rng.integers(20, 300)))
                    rows.append((s + 1, "purchase", t))
    events = pd.DataFrame(rows, columns=["session_id", "event_name", "event_time"])
    sessions_df = pd.DataFrame({"session_id": np.arange(1, sessions + 1), "device": device})
    if dirty:
        events = add_dirt(events, rng)
    events.insert(0, "event_id", np.arange(1, len(events) + 1))
    return events, sessions_df


def add_dirt(events, rng):
    extra = []
    by_session = events.groupby("session_id")["event_name"].apply(set)
    only_cart = by_session[by_session.apply(lambda s: s == {"view_item", "add_to_cart"})].index.to_numpy()
    for sid in rng.choice(only_cart, SEEDED["purchase_without_checkout"], replace=False):
        last = events.loc[events["session_id"] == sid, "event_time"].max()
        extra.append((int(sid), "purchase", last + pd.Timedelta(seconds=60)))
    only_view = by_session[by_session.apply(lambda s: s == {"view_item"})].index.to_numpy()
    drop_view = rng.choice(only_view, SEEDED["cart_without_view"], replace=False)
    out = events[~((events["session_id"].isin(drop_view)) & (events["event_name"] == "view_item"))]
    for sid in drop_view:
        extra.append((int(sid), "add_to_cart", pd.Timestamp("2024-06-15 12:00:00") + pd.Timedelta(seconds=int(sid))))
    out = pd.concat([out, pd.DataFrame(extra, columns=events.columns)], ignore_index=True)
    dup = out.sample(SEEDED["duplicate_events"], random_state=int(rng.integers(0, 10_000)))
    return pd.concat([out, dup], ignore_index=True).sort_values(["session_id", "event_time"], kind="stable").reset_index(drop=True)
