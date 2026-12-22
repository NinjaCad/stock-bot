import unittest

import numpy as np
import pandas as pd

from stockbot import config, engine
from stockbot.data import Market
from stockbot.strategies import STRATEGIES, buy_and_hold


def fake_market(n=1500, rate=0.0, seed=1):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2010-01-01", periods=n)
    raw = {}
    for t in config.TICKERS:
        close = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, n)))
        open_ = close * np.exp(rng.normal(0, 0.004, n))
        raw[t] = pd.DataFrame({
            "open": open_, "high": np.maximum(open_, close) * 1.004, "low": np.minimum(open_, close) * 0.996,
            "close": close, "adjclose": close, "dividend": np.where(np.arange(n) % 63 == 0, rng.uniform(0, 1), 0.0),
        }, index=dates)
    return Market(raw, pd.DataFrame({"close": rate * 100.0}, index=dates), dates)


def simulate(m, strat, **kw):
    sig, close = strat.build(m)
    return engine.run(m, sig.shift(1), close, **kw)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.m = fake_market()

    def test_buy_and_hold_matches_hand_calculation(self):
        sig, _ = buy_and_hold(self.m)
        r = engine.run(self.m, sig.shift(1), start=self.m.dates[10], cost_bps=10)
        o, c = self.m.open["SPY"].iloc[10], self.m.close["SPY"].iloc[-1]
        self.assertAlmostEqual(r.equity.iloc[-1], 10_000 / 1.001 * c / o, places=6)
        self.assertEqual(len(r.trades), 1)

    def test_signal_trades_at_next_open(self):
        sig = pd.DataFrame({"SPY": np.nan}, index=self.m.dates)
        sig.iloc[5], sig.iloc[8] = 1.0, 0.0
        t = engine.run(self.m, sig.shift(1), cost_bps=0).trades.iloc[0]
        self.assertEqual((t.entry_date, t.exit_date), (self.m.dates[6], self.m.dates[9]))
        o = self.m.open["SPY"]
        self.assertAlmostEqual(t.profit, 10_000 * (o.iloc[9] / o.iloc[6] - 1), places=6)

    def test_trade_profits_add_up_to_account_profit(self):
        for s in STRATEGIES:
            r = simulate(self.m, s, start=self.m.dates[300])
            if s.key == "vol_managed":
                continue  # pays borrowing interest, which is not part of any one trade
            with self.subTest(s.key):
                self.assertAlmostEqual(r.trades.profit.sum(), r.equity.iloc[-1] - 10_000, places=4)

    def test_never_spends_more_than_it_has(self):
        for s in STRATEGIES:
            r = simulate(self.m, s, start=self.m.dates[300])
            with self.subTest(s.key):
                self.assertGreater(r.equity.min(), 0)
                self.assertLessEqual(r.exposure, 1.5 if s.key == "vol_managed" else 1.0 + 1e-9)

    def test_costs_only_ever_hurt(self):
        s = next(s for s in STRATEGIES if s.key == "overnight")
        self.assertGreater(simulate(self.m, s, cost_bps=0).equity.iloc[-1], simulate(self.m, s, cost_bps=5).equity.iloc[-1])

    def test_idle_cash_earns_interest(self):
        m = fake_market(rate=0.05)
        sig = pd.DataFrame({"SPY": np.nan}, index=m.dates)
        years = (m.dates[-1] - m.dates[0]).days / 365
        self.assertAlmostEqual(engine.run(m, sig).equity.iloc[-1] / 10_000, np.exp(0.05 * years), delta=0.002)


class LookAheadTests(unittest.TestCase):
    def test_deleting_the_future_does_not_change_the_past(self):
        m = fake_market()
        for s in STRATEGIES:
            full = s.build(m)
            for cut in (700, 1111, 1333):
                part = s.build(m.until(cut))
                for a, b in zip(full, part):
                    if a is None:
                        continue
                    # The last 2 rows may differ only because the month-end calendar is unknown there.
                    with self.subTest(s.key, cut=cut):
                        pd.testing.assert_frame_equal(a.iloc[:cut - 2], b.iloc[:cut - 2])


if __name__ == "__main__":
    unittest.main()
