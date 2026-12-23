"""python3 -m unittest discover dashboard      (no internet needed)"""
from datetime import datetime
import unittest

import pandas as pd

import results
import serve
import signals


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

    def test_unknown_key_cannot_reach_other_files(self):
        self.assertIsNone(serve.detail("../../README"))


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
        self.assertEqual(serve.day_line({"A": .5, "B": .5}, q, [1, 2]), [[1, 5.0], [2, 0.0]])
        self.assertIsNone(serve.day_line({"C": 1.0}, q, [1]))   # never guess a missing price


if __name__ == "__main__":
    unittest.main()
