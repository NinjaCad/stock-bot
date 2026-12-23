"""python3 -m unittest discover dashboard      (no internet needed)"""
from datetime import datetime
import sys
import unittest

import numpy as np
import pandas as pd

import paper
import results
import signals
import snapshot


class Results(unittest.TestCase):
    def test_every_row_and_number_matches_the_files(self):
        shown = {r["key"]: r for r in results.load()["now"]}
        singles = pd.read_csv(results.OUT / "summary.csv")
        for r in singles.itertuples():
            s = shown.pop(r.key)
            self.assertEqual((s["capital"], s["profit"], s["trades"]), (r.capital, r.profit, r.trades))
            self.assertEqual(s["outcome"] == results.WORKED, r.verdict == "Worked")
            self.assertEqual(s["outcome"] == results.LOST, r.verdict == "Lost money")
            self.assertTrue(s.get("rule"), r.key)
        for r in pd.read_csv(results.OUT / "with_news.csv").itertuples():
            s = shown.pop(r.key)
            self.assertEqual((s["profit"], s["noNews"], s["trades"]), (r.full_profit, r.full_no_news_profit, r.trades))
            self.assertEqual(results.trades(r.key)["total"], r.trades)
        self.assertFalse(shown)

    def test_web_copy_uses_no_server_paths(self):
        for name in ("index.html", "app.js", "charts.js", "style.css"):
            text = (signals.HERE / "static" / name).read_text()
            for bad in ('href="/', 'src="/', "from '/", "'/api", "`/api"):
                self.assertNotIn(bad, text, name)


class Signals(unittest.TestCase):
    def test_market_calendar(self):
        def last(*t):
            return str(signals.last_final_session(datetime(*t, tzinfo=signals.NY)).date())
        self.assertEqual(last(2026, 12, 22, 18), "2026-12-22")
        self.assertEqual(last(2026, 12, 22, 12), "2026-12-21")
        self.assertEqual(last(2026, 12, 25, 18), "2026-12-24")   # Christmas
        self.assertEqual(last(2026, 4, 3, 18), "2026-04-02")     # Good Friday

    def test_a_signal_is_traded_at_the_next_open_and_nothing_later_is_shown(self):
        dates = pd.date_range("2026-12-21", periods=6, freq=signals.SESSION)
        sig = pd.DataFrame({"SPY": [0.0, 1.0, 0.0, 0.0, 0.0, 0.0]}, index=dates)
        got = signals.steps(sig, None, dates, dates[1])
        self.assertEqual(got[-1], {"at": signals.at(dates[2], 9, 30), "weights": {"SPY": 1.0}})

    def test_day_line_weights_each_holding(self):
        q = {"A": {"before": 100, "points": [[1, 110]]}, "B": {"before": 50, "points": [[1, 50], [2, 45]]}}
        self.assertEqual(snapshot.day_line({"A": .5, "B": .5}, q, [1, 2]), [[1, 5.0], [2, 0.0]])
        self.assertIsNone(snapshot.day_line({"C": 1.0}, q, [1]))   # never guess a missing price


class Paper(unittest.TestCase):
    COST, SPREAD, MIN = .0005, .01, .001

    def setUp(self):
        sys.path.insert(0, str(results.ROOT))
        from stockbot.data import Market
        rng, days = np.random.default_rng(1), pd.date_range("2027-01-04", periods=60, freq=signals.SESSION)
        close = pd.DataFrame(100 * np.exp(rng.normal(0, .02, (60, 3)).cumsum(0)), days, ["SPY", "A", "B"])
        open_ = close.shift(1).fillna(100) * np.exp(rng.normal(0, .01, (60, 3)))
        self.m = Market.from_tables(open_, close, close, close, pd.Series(.04, days))
        sig = pd.DataFrame(np.nan, days, ["SPY", "A", "B"])
        for i, w in ((0, (0, .5, .5)), (9, (1.5, 0, 0)), (20, (0, 0, 0)), (31, (.2, .3, .5)), (44, (.2, .3, .5))):
            sig.iloc[i] = w
        self.sig = sig

    def record(self, days, late=(), upto=None):
        lines = []
        for i in days:
            day = self.m.dates[i]
            now = signals.at(day, 18) if i not in late else signals.at(self.m.dates[i + 1], 11)
            line = paper.next_line(lines, self.m.until(i + 1) if upto is None else self.m, day, {"X": lambda m: self.sig.loc[:m.dates[-1]], "SPY": None},
                                   now, self.COST, self.SPREAD, self.MIN)
            lines.append(line)
        return lines

    def test_day_by_day_record_matches_the_backtester(self):
        from stockbot import engine
        lines = self.record(range(60))
        r = engine.run(self.m, self.sig.shift(1), None, self.m.dates[1], None, paper.CAPITAL, 5.0)
        mine = [x["accounts"]["X"]["value"] for x in lines[1:]]
        idle = paper.CAPITAL * .04 / 365   # the record earns one night of interest before the first trade
        np.testing.assert_allclose(mine, r.equity, rtol=2 * idle / paper.CAPITAL)
        self.assertAlmostEqual(sum(len(x["accounts"]["X"]["filled"]) for x in lines), r.orders)

    def test_a_late_order_waits_for_the_next_open(self):
        lines = self.record(range(3), late=(0,))
        self.assertEqual(lines[1]["accounts"]["X"]["filled"], [])
        self.assertEqual({f["session"] for f in lines[2]["accounts"]["X"]["filled"]}, {str(self.m.dates[2].date())})

    def test_missed_days_fill_no_new_orders(self):
        lines = self.record([0, 1, 15])   # the order decided on day 9 was never saved
        x = lines[-1]["accounts"]["X"]
        self.assertEqual((x["filled"], set(x["hold"])), ([], {"A", "B"}))
        self.assertEqual(x["order"]["weights"]["SPY"], 1.5)

    def test_a_recorded_day_is_never_written_again(self):
        lines = self.record([0, 1])
        self.assertIsNone(paper.next_line(lines, self.m.until(2), self.m.dates[1], {"X": None, "SPY": None}, 9e9, self.COST, self.SPREAD, self.MIN))


if __name__ == "__main__":
    unittest.main()
