import unittest

import numpy as np
import pandas as pd

from stockbot import fast_switch as f
from tests.test_last_winner import market


class FastSwitchTests(unittest.TestCase):
    def test_spacing_and_choice(self):
        m = market()
        s = f.signals(m, 2, 63, 10, 4).dropna(how="all")
        at = m.dates.get_indexer(s.index)
        self.assertEqual(set(np.diff(at)), {10})
        gain = m.close.iloc[at[5]] / m.close.iloc[at[5] - 63] - 1
        self.assertEqual(set(s.columns[s.iloc[5] > 0]), set(gain[list("BCDE")].nlargest(2).index))

    def test_never_sees_the_future(self):
        a, b = f.signals(market(), 2, 63, 10), f.signals(market("2013-12-20"), 2, 63, 10)
        cols = a.columns.union(b.columns)
        fill = lambda x: x.reindex(columns=cols).ffill().fillna(0)
        pd.testing.assert_frame_equal(fill(a).loc[b.index], fill(b))

    def test_stretches(self):
        days = pd.bdate_range("2000-01-03", "2002-12-31")
        e = pd.Series(np.linspace(10_000, 20_000, len(days)), days)
        x = f.stretches(e, 1)
        self.assertEqual(len(x), 25)
        self.assertAlmostEqual(x[0], e.loc[:"2000-12-31"].iloc[-1] / 10_000)


if __name__ == "__main__":
    unittest.main()
