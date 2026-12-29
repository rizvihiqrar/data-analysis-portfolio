"""A made-up financial sample: one row per segment, country, product and month.

Money is built in whole cents so the totals are exact. This is invented data, not the
Microsoft sample workbook the idea mentions.
"""
import numpy as np
import pandas as pd

SEGMENTS = ["Government", "Midmarket", "Enterprise", "Small Business", "Channel Partners"]
COUNTRIES = ["Canada", "France", "Germany", "Mexico", "United States"]
PRODUCTS = {  # name: (manufacturing price, sale price) in dollars
    "Amarilla": (260.00, 350.00),
    "Carretera": (3.00, 20.00),
    "Montana": (5.00, 15.00),
    "Paseo": (10.00, 125.00),
    "Velo": (120.00, 300.00),
    "VTT": (250.00, 300.00),
}
DISCOUNTS = {"None": 0.0, "Low": 0.02, "Medium": 0.05, "High": 0.10}


def make_sales(seed=21, rows=700):
    rng = np.random.default_rng(seed)
    names = list(PRODUCTS)
    out = []
    for i in range(rows):
        product = names[int(rng.integers(0, len(names)))]
        mfg, price = PRODUCTS[product]
        units = int(rng.integers(200, 3000))
        band = list(DISCOUNTS)[int(rng.integers(0, 4))]
        gross = round(units * price * 100)
        discount = round(gross * DISCOUNTS[band])
        cogs = round(units * mfg * 100)
        month = int(rng.integers(1, 13))
        out.append(
            {
                "segment": SEGMENTS[int(rng.integers(0, len(SEGMENTS)))],
                "country": COUNTRIES[int(rng.integers(0, len(COUNTRIES)))],
                "product": product,
                "discount_band": band,
                "units": units,
                "gross_sales": gross / 100,
                "discounts": discount / 100,
                "cogs": cogs / 100,
                "month": f"2024-{month:02d}",
            }
        )
    return pd.DataFrame(out)
