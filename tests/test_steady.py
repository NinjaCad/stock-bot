import unittest

import numpy as np
import pandas as pd

from stockbot import last_winner, steady
from tests.test_last_winner import market


class SteadyTests(unittest.TestCase):
    def test_yearly_version_is_last_years_winner(self):
        m = market()
        a = steady.signals(m, 1, 12, 12, False).dropna(how="all")
        b = last_winner.signals(m)[0].dropna(how="all")
        self.assertEqual(list(a.index), list(b.index))
        self.assertEqual(list(a.idxmax(axis=1)), list(b.idxmax(axis=1)))

    def test_switch_months(self):
        s = steady.signals(market(), 2, 6, 6, False, 2).dropna(how="all")
        self.assertEqual(set(s.index.month), {2, 8})

    def test_safety_switch_holds_nothing_in_a_falling_market(self):
        m = market()
        m.close["SPY"] = np.linspace(200, 100, len(m.dates))
        self.assertFalse((steady.signals(m, 2, 3, 6, True).fillna(0) > 0).any().any())

    def test_never_sees_the_future(self):
        for safe in (False, True):
            whole, short = steady.signals(market(), 2, 6, 6, safe), steady.signals(market("2013-12-20"), 2, 6, 6, safe)
            cols = whole.columns.union(short.columns)
            fill = lambda x: x.reindex(columns=cols).ffill().fillna(0)
            pd.testing.assert_frame_equal(fill(whole).loc[short.index], fill(short))


if __name__ == "__main__":
    unittest.main()
