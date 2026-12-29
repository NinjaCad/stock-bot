import unittest

import numpy as np
import pandas as pd

from stockbot import company, warning_signs as w
from tests.test_last_winner import market


def full(end="2015-06-30"):
    m = market(end)
    days = pd.date_range("2009-01-01", "2015-12-31")
    m.mood = pd.Series(np.sin(np.arange(len(days)) / 90), days)
    reports = pd.DataFrame([("B", "sales", f, v, 100.0) for f, v in (("2012-02-01", 90.0), ("2012-05-01", 80.0), ("2012-08-01", 120.0))]
                           + [("C", "profit", "2012-02-01", -5.0, 1.0)], columns=["ticker", "what", "filed", "value", "year_before"])
    warnings = pd.DataFrame([("D", "2013-03-01", "report will be late"), ("E", "2013-03-01", "checked")], columns=["ticker", "filed", "why"])
    for d in (reports, warnings):
        d["filed"] = pd.to_datetime(d.filed)
    return m, w.flags(m, m.close[list("ABCDE")], reports, warnings)


class WarningSignTests(unittest.TestCase):
    def test_reports_count_from_the_day_after_filing(self):
        _, f = full()
        sales = f["sales"]["B"]
        self.assertFalse(sales.loc[:"2012-05-01"].any())
        self.assertTrue(sales.loc["2012-05-02":"2012-08-01"].all())
        self.assertFalse(sales.loc["2012-08-02":].any())
        self.assertFalse(f["losses"].any().any())
        self.assertTrue(f["filing"]["D"].loc["2013-03-04":"2014-02-27"].all())
        self.assertFalse(f["filing"]["D"].loc[:"2013-03-01"].any() or f["filing"]["E"].any())

    def test_flagged_stock_is_sold_and_not_bought(self):
        m, f = full()
        s = w.signals(m, 4, 63, 21, 0, ("filing",), f).ffill()
        self.assertTrue((s["D"].loc["2013-03-04":"2014-02-27"].fillna(0) == 0).all())

    def test_no_rules_matches_the_plain_strategy(self):
        from stockbot import fast_switch
        m, f = full()
        a, b = w.signals(m, 2, 63, 21, 3, (), f), fast_switch.signals(m, 2, 63, 21, 3)
        pd.testing.assert_frame_equal(a[b.columns].dropna(how="all"), b.dropna(how="all"), check_freq=False)

    def test_never_sees_the_future(self):
        (m, f), (n, g) = full(), full("2013-12-20")
        rules = tuple(w.RULES)
        a, b = w.signals(m, 2, 63, 21, 0, rules, f), w.signals(n, 2, 63, 21, 0, rules, g)
        cols = a.columns.union(b.columns)
        fill = lambda x: x.reindex(columns=cols).ffill().fillna(0)
        pd.testing.assert_frame_equal(fill(a).loc[b.index[:-1]], fill(b).iloc[:-1])

    def test_report_reader_compares_with_the_same_quarter(self):
        row = lambda s, e, v, f: {"start": s, "end": e, "val": v, "filed": f}
        facts = {"Revenues": {"units": {"USD": [row("2011-01-01", "2011-03-31", 50, "2012-05-01"), row("2012-01-01", "2012-03-31", 40, "2012-05-01"),
                                                row("2011-07-01", "2012-03-31", 999, "2012-05-01")]}}}
        r = company._reports(facts, ["Revenues"])
        self.assertEqual(r[["value", "year_before"]].values.tolist(), [[40, 50]])


if __name__ == "__main__":
    unittest.main()
