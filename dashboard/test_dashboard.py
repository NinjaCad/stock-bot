"""python3 -m unittest discover dashboard      (no internet needed)"""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

import build_site
import history
import paper
import paper_rules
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
        for r in pd.read_csv(results.OUT / "futures_options.csv").itertuples():
            s = shown.pop(r.key)
            self.assertEqual((s["profit"], s["drop"], s["data"]), (r.profit, r.max_drawdown_pct, r.kind))
            self.assertEqual(s["outcome"] == results.WORKED, r.verdict == "Worked")
        self.assertFalse(shown)

    def test_only_rules_with_live_signals_can_lead(self):
        self.assertTrue(set(paper.KEYS) <= {r["key"] for r in results.load()["now"] if r["kind"] in snapshot.LIVE})
        self.assertNotIn("deriv", snapshot.LIVE)

    def test_web_copy_uses_no_server_paths(self):
        for name in ("index.html", "app.js", "charts.js", "style.css"):
            text = (signals.HERE / "static" / name).read_text()
            for bad in ('href="/', 'src="/', "from '/", "'/api", "`/api"):
                self.assertNotIn(bad, text, name)


    def test_deposits_match_adding_money_by_hand(self):
        days = [f"2027-0{m}-{d:02d}" for m in (1, 2, 3) for d in (4, 11, 18)]
        v = pd.Series([100, 110, 90, 120, 130, 100, 80, 160, 200.0], days)
        got, n = results.deposits(v)
        self.assertEqual(n, 2)   # none in the first month
        self.assertAlmostEqual(got.iloc[-1], 200 / 120 + 200 / 80)
        self.assertEqual(list(got.iloc[:4]), [0, 0, 0, 1])


    def test_tax_factors_match_the_file_and_the_right_spy_dates(self):
        d = pd.read_csv(results.OUT / "after_tax.csv")
        got = results.taxes()
        self.assertEqual(set(got), set(d.key) - {"SPY"})
        jepi, spy = d[d.key == "jepi"].iloc[0], d[(d.key == "SPY") & (d.start == "2020-05-21")].iloc[0]
        x = got["jepi"][0]
        self.assertAlmostEqual(x["start"] * 10_000, jepi.after_tax_final_start)
        self.assertAlmostEqual(x["spyMonth"] * 100, spy.after_tax_final_monthly)
        self.assertIsNone(got["bxm"][0])   # not estimated stays blank, never 0


    def test_page_states_the_tax_rates_the_backtester_used(self):
        root = Path(__file__).parent
        rates = dict(re.findall(r"^(TAX_\w+) = ([\d.]+)", (root.parent / "stockbot/config.py").read_text(), re.M))
        page = (root / "static/app.js").read_text()
        self.assertIn(f"{float(rates['TAX_ORDINARY']):.0%} on interest", page)
        self.assertIn(f"{float(rates['TAX_LONG']):.0%} on longer gains", page)


    def test_single_stock_summary_matches_every_row(self):
        s = results.single_stocks()
        self.assertEqual(s["tests"], sum(len(x["rules"]) for x in s["by"].values()))
        self.assertEqual(s["beat"], sum(r[4] for x in s["by"].values() for r in x["rules"]))
        for i, rule in enumerate(s["rules"]):   # each stock's rows point at the right rule
            self.assertEqual(rule["beat_hold"], sum(r[4] for x in s["by"].values() for r in x["rules"] if r[0] == i))
        self.assertIsNotNone(s["mainLuck"])
        self.assertEqual(set(s["by"]), set(history.STOCKS))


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


class Rules(unittest.TestCase):
    def test_rule_is_never_changed(self):
        # Fixed before the first pretend trade. If this fails, put the rule back; do not update the number.
        now = hashlib.sha256(json.dumps(paper_rules.RULE, sort_keys=True).encode()).hexdigest()
        self.assertEqual(now, "55dff6ccc082e63be60df22aae7f99f73e6bd7391a1dc5971bd2d67adf9d0f4b")
        self.assertEqual(set(paper_rules.RULE["luck"]["each"]), set(paper.KEYS))

    def test_needs_both_parts_and_is_judged_once(self):
        def day(d, **v):
            return {"session": d, "accounts": {k: {"value": x} for k, x in v.items()}}
        lines = [day("2026-12-22", SPY=100, A=100, B=100, C=100, D=100), day("2027-06-01", SPY=90, A=91, B=80, C=95, D=90),
                 day("2027-12-23", SPY=110, A=111, B=150, C=110, D=111)]
        early = paper_rules.judge(lines[:2])
        self.assertFalse(early["final"])
        self.assertEqual(paper_rules.judge(lines[:1])["accounts"], {})
        done = paper_rules.judge(lines)
        self.assertTrue(done["final"])
        self.assertEqual({k: a["pass"] for k, a in done["accounts"].items()}, {"A": True, "B": False, "C": False, "D": True})
        self.assertEqual(paper_rules.judge([*lines, day("2027-12-24", SPY=10, A=1, B=99, C=99, D=1)]), done)


class History(unittest.TestCase):
    def setUp(self):
        self.days = pd.date_range("2030-01-01", periods=8, freq="D")

    def test_crash_runs_from_the_high_to_the_day_it_is_beaten(self):
        v = pd.Series([90, 100, 85, 70, 95, 100, 101, 99.0], self.days)
        got, = history.crashes(v)
        self.assertEqual((got["peak"], got["low"], got["back"], got["fall"]), ("2030-01-02", "2030-01-04", "2030-01-06", -30.0))
        self.assertIsNone(history.crashes(v.iloc[:5])[0]["back"])
        self.assertEqual(history.crashes(pd.Series([100, 81, 101.0], self.days[:3])), [])

    def test_span_compares_the_same_days(self):
        v, m = pd.Series([1, 2, 1, 4, 4, 4, 4, 4.0], self.days), pd.Series(range(1, 9), self.days, dtype=float)
        got = history.span(v, self.days[1], self.days[3], m)
        self.assertEqual((got["grew"], got["drop"], got["market"], got["yearly"]), (2.0, -50.0, 2.0, None))

    def test_market_follows_spy_only_after_the_file_ends(self):
        french, spy = pd.Series([.1, -.5], self.days[:2]), pd.Series([1, 9, 18, 27.0], self.days[:4])
        np.testing.assert_allclose(history.join_market(french, spy), [1, 1.1, .55, 1.1, 1.65])

    def test_missed_split_is_fixed_once(self):
        d = pd.to_datetime(["1986-06-05", "1986-06-06", "1986-06-09"])
        p = history.fix_splits("TRV", pd.Series([20, 20, 10.0], d))
        self.assertEqual(list(p), [10, 10, 10])
        self.assertEqual(list(history.fix_splits("TRV", p)), [10, 10, 10])


class Site(unittest.TestCase):
    def test_page_files_carry_a_version(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "site"
            shutil.copytree(signals.HERE / "static", out)
            build_site.stamp(out)
            self.assertRegex((out / "index.html").read_text(), r'src="app\.js\?v=\w{10}"')
            self.assertRegex((out / "app.js").read_text(), r"'\./charts\.js\?v=\w{10}'")


if __name__ == "__main__":
    unittest.main()
