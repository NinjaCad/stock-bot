import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd

from stockbot import engine, luck, taxes
from stockbot.data import Market


def market(prices, dates, dividend=None):
    c = pd.DataFrame(prices, dates)
    m = Market.from_tables(c, c, c, c, pd.Series(0.0, dates))
    m.payout = pd.DataFrame(0.0, dates, c.columns) if dividend is None else dividend
    return m


def held(prices, dates, sells=None):
    """One unit bought on day 0. `sells` lists days when it is sold, and bought back the same day."""
    fills = [(0, "A", 1.0, prices[0], 0.0)]
    for i in sells or []:
        fills += [(i, "A", -1.0, prices[i], 0.0), (i, "A", 1.0, prices[i], 0.0)]
    return SimpleNamespace(equity=pd.Series(prices, dates, dtype=float), fills=fills, interest=np.zeros(len(dates)))


class TaxTests(unittest.TestCase):
    def test_long_and_short_term_rates(self):
        long = pd.DatetimeIndex(["2020-01-02", "2021-06-01"])
        short = pd.DatetimeIndex(["2020-01-02", "2020-06-01"])
        for dates, rate in ((long, 0.15), (short, 0.22)):
            after = taxes.from_trades(held([100.0, 200.0], dates), market({"A": [100.0, 200.0]}, dates), 100.0)
            self.assertAlmostEqual(after[0], 2 - rate)

    def test_losses_carry_forward(self):
        dates = pd.DatetimeIndex(["2020-01-02", "2020-06-01", "2021-05-03"])
        p = [100.0, 50.0, 90.0]  # lose 50 in 2020, gain 40 in 2021: no tax at all
        self.assertAlmostEqual(taxes.from_trades(held(p, dates, [1]), market({"A": p}, dates), 100.0)[0], 0.9)

    def test_dividends_are_taxed_once(self):
        dates = pd.DatetimeIndex(["2020-01-02", "2021-03-01", "2021-06-01"])
        p = [100.0, 104.0, 104.0]  # the whole 4% rise is a reinvested dividend
        pay = pd.DataFrame({"A": [0, 0.04, 0]}, dates)
        self.assertAlmostEqual(taxes.from_trades(held(p, dates), market({"A": p}, dates, pay), 100.0)[0], 1.04 - 0.04 * 0.15)

    def test_a_deposit_matches_an_account_opened_that_day(self):
        rng = np.random.default_rng(4)
        dates = pd.bdate_range("2018-01-02", periods=900)
        p = {t: 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, 900))) for t in "AB"}
        pay = pd.DataFrame(0.0, dates, list("AB"))
        pay.iloc[40::63] = 0.005
        m = market(p, dates, pay)
        w = pd.DataFrame(np.nan, dates, list("AB"))
        for i in range(0, 900, 20):
            w.iloc[i] = [1.0, 0.0] if (i // 20) % 3 else [0.0, 1.0]
        whole = engine.run(m, w, None, dates[0], None, 1000, 0)
        after = taxes.from_trades(whole, m, 1000)
        days = taxes.deposit_days(dates)
        for k in (3, 17, 30):
            # Joins at day's close; opening that day at the same price must give the same result.
            alone = engine.run(m, w, None, dates[days[k]], None, 1000, 0)
            self.assertAlmostEqual(after[k + 1], taxes.from_trades(alone, m, 1000)[0], places=9)

    def test_futures_rule(self):
        dates = pd.DatetimeIndex(["2020-01-02", "2020-06-01"])
        after = taxes.from_futures(pd.Series([100.0, 200.0], dates), pd.Series(0.0, dates), 100.0)
        self.assertAlmostEqual(after[0], 2 - (0.6 * 0.15 + 0.4 * 0.22))


class LuckTests(unittest.TestCase):
    def test_noise_is_luck_and_a_real_edge_is_not(self):
        rng = np.random.default_rng(1)
        gap = pd.DataFrame(rng.normal(0, 0.02, (120, 40)), pd.date_range("2017-01-31", periods=120, freq="ME"))
        gap[40] = rng.normal(0.012, 0.02, 120)
        d = luck.score(gap, draws=2000)
        self.assertLess(d.luck_all_tests_pct[40], 1)
        self.assertGreater(d.luck_all_tests_pct[:40].min(), 5)
        self.assertTrue((d.luck_all_tests_pct >= d.luck_pct).all())


if __name__ == "__main__":
    unittest.main()
