"""Older, broader check: every US-listed stock, dead ones included, from Kenneth French's free library.

These are ready-made monthly portfolios, so there are no individual trades to log.
"""
import numpy as np
import pandas as pd

from . import config
from .sources import french

# (name, French file, column, rough share of the account traded per month, buys plus sells)
# The traded shares are our own rough guesses and only affect the "after costs" column.
PORTFOLIOS = [
    ("Momentum, top 10%", "10_Portfolios_Prior_12_2", "Hi PRIOR", 0.70),
    ("Momentum, large stocks only", "6_Portfolios_ME_Prior_12_2", "BIG HiPRIOR", 0.50),
    ("Last month's losers", "10_Portfolios_Prior_1_0", "Lo PRIOR", 1.80),
    ("Cheapest 10% (value)", "Portfolios_Formed_on_BE-ME", "Hi 10", 0.08),
    ("Most profitable 10%", "Portfolios_Formed_on_OP", "Hi 10", 0.06),
    ("Slowest-growing 10%", "Portfolios_Formed_on_INV", "Lo 10", 0.12),
    ("Calmest 10%", "Portfolios_Formed_on_VAR", "Lo 10", 0.60),
    ("Highest dividend 10%", "Portfolios_Formed_on_D-P", "Hi 10", 0.08),
    ("Smallest 10%", "Portfolios_Formed_on_ME", "Lo 10", 0.05),
]
WINDOWS = [("2000-01-01", "2016-12-31"), ("2017-01-01", None)]
CRASHES = {"Dot-com crash": ("2000-09-01", "2002-09-30"), "2008 crash": ("2007-11-01", "2009-02-28")}


def load(refresh=False):
    f = french("F-F_Research_Data_Factors", refresh)
    out = {"Whole US market": (f["Mkt-RF"] + f["RF"], 0.0)}
    for name, file, col, traded in PORTFOLIOS:
        out[name] = (french(file, refresh)[col], traded)
    ind = french("12_Industry_Portfolios", refresh)
    past = (1 + ind).rolling(12).apply(np.prod, raw=True)
    picks = (past.rank(axis=1, ascending=False) <= 3).shift(1)
    out["Industry momentum, top 3 of 12"] = (ind.where(picks).mean(axis=1), 0.35)
    return out


def table(refresh=False, capital=config.CAPITAL, cost=config.COST_BPS):
    data = load(refresh)
    market = data["Whole US market"][0]
    rows = []
    for name, (r, traded) in data.items():
        row = {"portfolio": name}
        for a, b in WINDOWS:
            x, y = r.loc[a:b], market.loc[a:b]
            net = x - traded * cost / 1e4
            gap = net - y
            tag = a[:4]
            row[f"profit_{tag}"] = capital * ((1 + net).prod() - 1)
            row[f"t_{tag}"] = gap.mean() / gap.std() * np.sqrt(len(gap)) if gap.std() > 0 else np.nan
            row[f"end_{tag}"] = x.index[-1].date()
        for crash, (a, b) in CRASHES.items():
            row[crash] = 100 * ((1 + r.loc[a:b]).prod() - 1)
        rows.append(row)
    return pd.DataFrame(rows).set_index("portfolio")
