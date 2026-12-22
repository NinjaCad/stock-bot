import unittest

import numpy as np
import pandas as pd

from stockbot import combos, config, engine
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
    m = Market(raw, pd.DataFrame({"close": rate * 100.0}, index=dates), dates)
    days = pd.date_range(dates[0] - pd.Timedelta(days=500), dates[-1])
    m.mood = pd.Series(rng.normal(size=len(days)).cumsum(), index=days)
    m.uncertainty = pd.Series(rng.uniform(50, 200, len(days)), index=days)
    return m


def fake_sp500(m, seed=2):
    """90 stocks that join and leave the index, and release earnings at random times."""
    rng = np.random.default_rng(seed)
    n, names = len(m.dates), [f"S{i}" for i in range(90)]
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.025, (n, 90)), axis=0)), m.dates, names)
    close.iloc[900:, :5] = np.nan  # five companies vanish
    open_ = close * np.exp(rng.normal(0, 0.004, close.shape))
    tables = [open_, np.maximum(open_, close) * 1.004, np.minimum(open_, close) * 0.996, close]
    for t, f in zip(tables, ("open", "high", "low", "close")):
        t["SPY"] = getattr(m, f)["SPY"]
    member = pd.DataFrame(True, m.dates, close.columns)
    member["SPY"] = False
    member.iloc[:600, 80:90] = False
    when = [m.dates[d] + pd.Timedelta(hours=float(h)) for d, h in zip(rng.integers(5, n, 1500), rng.uniform(6, 21, 1500))]
    news = pd.DataFrame({"ticker": rng.choice(names, 1500), "accepted": pd.DatetimeIndex(when).tz_localize("America/New_York")})
    ok = member & close.notna()
    m.earnings = news.assign(ticker=rng.choice(config.DOW_2016, len(news))).sort_values("accepted", ignore_index=True)
    return Market.from_tables(*tables, m.rate, mood=m.mood, uncertainty=m.uncertainty, member=ok, cohort=ok, earnings=news.sort_values("accepted", ignore_index=True))


def simulate(m, strat, **kw):
    m = m if strat.market == "funds" else fake_sp500(m)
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
        sp = fake_sp500(m)
        for s in STRATEGIES:
            mm = m if s.market == "funds" else sp
            full = s.build(mm)
            for cut in (700, 1111, 1333):
                part = s.build(mm.until(cut))
                for a, b in zip(full, part):
                    if a is None:
                        continue
                    # The last 2 rows may differ only because the month-end calendar is unknown there.
                    with self.subTest(s.key, cut=cut):
                        pd.testing.assert_frame_equal(a.iloc[:cut - 2], b.reindex(columns=a.columns).iloc[:cut - 2])

    def test_news_mixes_do_not_look_ahead_either(self):
        m = fake_market()
        sp = fake_sp500(m)
        for key, s, _, build in combos.mixes():
            mm = m if s.market == "funds" else sp
            full, part = build(mm), build(mm.until(1111))
            with self.subTest(key):
                pd.testing.assert_frame_equal(full.iloc[:1109], part.reindex(columns=full.columns).iloc[:1109])

    def test_earnings_trade_comes_after_the_reaction_day(self):
        m = fake_sp500(fake_market())
        s = next(s for s in STRATEGIES if s.key == "earnings_good")
        news = {(t, w.tz_localize(None)) for t, w in zip(m.earnings.ticker, m.earnings.accepted)}
        for t in simulate(fake_market(), s).trades.itertuples():
            self.assertTrue(any(k == t.ticker and w < t.entry_date for k, w in news))


if __name__ == "__main__":
    unittest.main()
