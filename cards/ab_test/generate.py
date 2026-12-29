"""A made-up mobile-game experiment shaped like the public Cookie Cats data.

This is a generated stand-in, not the public file. The group sizes and the retention
rates are set close to the published figures so the analysis behaves the same way,
but every row here is random.
"""
import numpy as np
import pandas as pd

RATES = {  # (1-day retention, 7-day retention) the generator aims for
    "gate_30": (0.4482, 0.1902),
    "gate_40": (0.4423, 0.1820),
}
SEEDED = {"duplicate_users": 20, "absurd_outliers": 1}


def make_experiment(seed=5, users=90_189, dirty=True):
    rng = np.random.default_rng(seed)
    version = np.where(rng.random(users) < 0.5, "gate_30", "gate_40")
    r1 = np.array([RATES[v][0] for v in version])
    r7 = np.array([RATES[v][1] for v in version])
    day1 = rng.random(users) < r1
    day7 = rng.random(users) < r7
    rounds = np.minimum(rng.geometric(0.02, users) - 1, 4000)
    frame = pd.DataFrame(
        {
            "userid": rng.permutation(users) * 100 + 116,
            "version": version,
            "sum_gamerounds": rounds,
            "retention_1": day1,
            "retention_7": day7,
        }
    )
    if dirty:
        dup = frame.iloc[1:].sample(SEEDED["duplicate_users"], random_state=seed)  # row 0 gets the outlier below
        frame = pd.concat([frame, dup], ignore_index=True)
        frame.loc[0, "sum_gamerounds"] = 49_854
    return frame
