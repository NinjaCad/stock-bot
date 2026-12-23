"""How likely is a result this good if the strategy has no real edge over SPY?

We take each strategy's monthly lead over SPY, remove its average so the true edge is zero, and replay history
10,000 times by shuffling blocks of about six months. All strategies are shuffled together, so ones that move alike
count as nearly one try. This follows White's Reality Check (2000).
"""
import numpy as np
import pandas as pd

DRAWS, BLOCK = 10_000, 6


def leads(curves, spy):
    """Monthly return minus SPY's, one column per strategy, blank before a strategy starts."""
    monthly = lambda s: s.resample("ME").last().pct_change()
    bench = monthly(spy)
    return pd.DataFrame({k: monthly(c.dropna()).sub(bench) for k, c in curves.items()}).dropna(how="all")


def score(gap, draws=DRAWS, block=BLOCK, seed=0):
    x = gap.to_numpy()
    n, k = x.shape
    ok = np.isfinite(x)
    count = ok.sum(axis=0)
    mean = np.nansum(x, axis=0) / count
    se = np.nanstd(x, axis=0, ddof=1) / np.sqrt(count)
    t = mean / se
    z = np.where(ok, x - mean, 0.0)
    rng = np.random.default_rng(seed)
    alone, best = np.zeros(k), np.empty(draws)
    for d in range(0, draws, 500):
        m = min(500, draws - d)
        idx = np.empty((m, n), int)
        idx[:, 0] = rng.integers(0, n, m)
        jump, fresh = rng.random((m, n)) < 1 / block, rng.integers(0, n, (m, n))
        for i in range(1, n):
            idx[:, i] = np.where(jump[:, i], fresh[:, i], (idx[:, i - 1] + 1) % n)
        times = np.zeros((m, n))
        np.add.at(times, (np.arange(m)[:, None], idx), 1)
        c = times @ ok
        mu = times @ z / np.maximum(c, 1)
        var = times @ (z ** 2) / np.maximum(c, 1) - mu ** 2
        fake = mu / np.sqrt(np.maximum(var, 1e-18) / np.maximum(c, 1))
        alone += (fake >= t).sum(axis=0)
        best[d:d + m] = fake.max(axis=1)
    return pd.DataFrame({"months": count, "edge_t": t, "luck_pct": 100 * (alone + 1) / (draws + 1),
                         "luck_all_tests_pct": 100 * ((best[:, None] >= t).sum(axis=0) + 1) / (draws + 1), "tests_counted": k}, index=gap.columns)


def beta(curves, spy):
    """How much each strategy moves when SPY moves 1%, by month."""
    monthly = lambda s: s.resample("ME").last().pct_change()
    b = monthly(spy)
    out = {}
    for k, c in curves.items():
        d = pd.concat([monthly(c.dropna()), b], axis=1, sort=True).dropna()
        out[k] = d.cov().iloc[0, 1] / d.iloc[:, 1].var()
    return pd.Series(out)
