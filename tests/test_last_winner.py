import unittest

import numpy as np
import pandas as pd

from stockbot import last_winner
from stockbot.data import Market


def market(end="2015-06-30"):
    days = pd.bdate_range("2010-12-01", end)
    rng = np.random.default_rng(5)
    c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.02, (len(days), 6)), axis=0)), days, ["SPY", *"ABCDE"])
    member = pd.DataFrame(True, days, c.columns)
    member["A"] = False
    c["A"] = 100 * np.exp(np.arange(len(days)) * 0.01)      # the runaway winner, but never in the index
    return Market.from_tables(c, c, c, c, pd.Series(0.0, days), member=member)


class LastWinnerTests(unittest.TestCase):
    def test_buys_last_calendar_years_best_member(self):
        m = market()
        sig, _ = last_winner.signals(m)
        chosen = sig.dropna(how="all")
        self.assertEqual([d.year for d in chosen.index], [2011, 2012, 2013, 2014])
        for day, row in chosen.iterrows():
            before = m.close[m.close.index.year < day.year].iloc[-1]
            gain = (m.close.loc[day] / before - 1)[list("BCDE")]
            self.assertEqual(row.idxmax(), gain.idxmax())
            self.assertEqual(row["A"], 0)
            self.assertEqual(day, m.dates[m.dates.year == day.year][-1])

    def test_never_sees_the_future(self):
        whole, short = last_winner.signals(market(), n=2, month=7)[0], last_winner.signals(market("2013-12-20"), n=2, month=7)[0]
        pd.testing.assert_frame_equal(whole.loc[short.index], short)


if __name__ == "__main__":
    unittest.main()
