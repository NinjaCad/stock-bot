import unittest

import numpy as np
import pandas as pd

from stockbot import derivatives as dv


def fake_futures(n=1200, rate=0.0, seed=3):
    rng = np.random.default_rng(seed)
    f = object.__new__(dv.Futures)
    f.dates = pd.bdate_range("2012-01-02", periods=n)
    f.rate = pd.Series(rate, f.dates)
    f.close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.0002, 0.01, (n, 12)), axis=0)), f.dates, list(dv.FUTURES))
    f.open = f.close * np.exp(rng.normal(0, 0.003, f.close.shape))
    f.value = f.close * 100
    return f


class FuturesTests(unittest.TestCase):
    def test_trades_add_up_to_profit(self):
        f = fake_futures()
        for rule in (f.trend(), f.turtle(), f.sp500(2), f.sp500(2, True)):
            for whole in (False, True):
                curve, trades, _ = f.run(rule, f.dates[300], capital=50_000, whole=whole)
                self.assertAlmostEqual(trades.profit.sum(), curve.iloc[-1] - 50_000, places=4)

    def test_short_position_earns_when_price_falls(self):
        f = fake_futures()
        w = pd.DataFrame({"SPY": np.nan}, index=f.dates)
        w.iloc[10] = -1.0
        curve, _, _ = f.run(w, f.dates[11], f.dates[50], cost_bps=0)
        self.assertAlmostEqual(curve.iloc[-1], 10_000 * (2 - f.close["SPY"].iloc[50] / f.open["SPY"].iloc[11]), places=5)

    def test_rules_never_see_the_future(self):
        f = fake_futures()
        g = fake_futures()
        for k in ("close", "open", "value", "rate"):
            setattr(g, k, getattr(g, k).iloc[:900])
        g.dates = g.dates[:900]
        for rule in ("trend", "turtle"):
            a, b = getattr(f, rule)(), getattr(g, rule)()
            pd.testing.assert_frame_equal(a.iloc[:898], b.iloc[:898])

    def test_margin_call_closes_everything(self):
        f = fake_futures()
        f.close.iloc[500:, 0] *= 0.93
        f.open.iloc[500:, 0] *= 0.93
        w = pd.DataFrame({"SPY": np.nan}, index=f.dates)
        w.iloc[498] = 9.0
        _, trades, info = f.run(w, f.dates[499], f.dates[600])
        self.assertEqual(info["margin_calls"], 1)
        self.assertEqual(trades.status.iloc[0], "closed")

    def test_vix_expiry_dates(self):
        self.assertEqual(str(dv._vix_expiry(2020, 3).date()), "2020-03-18")
        self.assertEqual(str(dv._vix_expiry(2013, 5).date()), "2013-05-22")

    def test_vix_trades_add_up(self):
        days = pd.bdate_range("2015-01-01", periods=200)
        rng = np.random.default_rng(1)
        table = pd.DataFrame({days[60]: 18.0, days[100]: 19.0, days[199] + pd.Timedelta(days=30): 20.0}, index=days) + rng.normal(0, .3, (200, 3))
        curve, trades, _ = dv.vix_roll(table, pd.Series(14.0, days), pd.Series(0.0, days), days[20], both=True)
        self.assertAlmostEqual(trades.profit.sum(), curve.iloc[-1] - 10_000, places=5)


if __name__ == "__main__":
    unittest.main()
